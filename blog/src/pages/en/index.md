---
layout: ../../layouts/Post.astro
title: "An MCP server for underwriting data"
description: "Eight read-only tools for querying external sources and checking their responses."
---

<p class="lead">I built an "MCP server": a bridge between an AI agent and the real world
(addresses, companies, sanctions). Here is why this is not just "plugging in an API",
explained simply, for everyone.</p>

## Project overview

### The problem, in one sentence

An AI agent can **talk**, but it cannot **do** anything on its own. To help an insurer, it has to
be able to verify an address, find a company, or check whether a client appears on a sanctions
list. So it needs **tools**.

### What is an "MCP server"?

[MCP (*Model Context Protocol*)](https://modelcontextprotocol.io/) is a standard way to give
tools to an AI agent.

> Think of a universal power socket: any agent can plug into it and use the same tools, with no
> custom wiring.

My server exposes **8 tools** for insurance. Each one is backed by an official public source
(the links point to their documentation):

- **Geocode** a French address, where is the risk located? ([BAN / API Adresse](https://adresse.data.gouv.fr/api-doc/adresse))
- **Find** a company by name or SIREN ([Recherche d'entreprises](https://recherche-entreprises.api.gouv.fr/docs))
- **Estimate** weather exposure, flood, storm, heat ([Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api))
- **Convert** an amount between currencies ([Frankfurter](https://frankfurter.dev/))
- **List** a country's public holidays ([Nager.Date](https://date.nager.at/Api))
- **Screen** sanctions and politically exposed persons, PEP ([OpenSanctions](https://www.opensanctions.org/) via [yente](https://www.opensanctions.org/docs/yente/))
- **Identify** a legal entity and its parent, LEI code ([GLEIF](https://www.gleif.org/en/lei-data/gleif-api))
- **Detect** adverse media ([GDELT](https://www.gdeltproject.org/data.html))

![Real tool calls: a geocoded address (BAN) and an FX conversion (Frankfurter), typed and sourced results](/underwriting-data-tools/proof/tool-output.png)

## System architecture

The client starts a local process and communicates over stdio. Risk tools use approved hosts. Sensitive screening depends on separately enabled local services. Redis caching is optional.

[Design document](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/docs/architecture.md) · [Original diagram](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/docs/architecture.png)

<div id="architecture-explorer"></div>

### Interfaces and dependencies

| Interface | Adapter | Related example |
|---|---|---|
| `HttpPort` | `ResilientHttpClient` | `BAN · Frankfurter` |
| `Cache` | `RedisCache` | `NullCache` |
| `ScreeningPort` | `YenteAdapter` | `screen_entity` |

[Follow the workflow](#arch-workflow) · [View the sequence](#arch-sequence)

## Architecture decisions

<div id="decisions"></div>

[Project references](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/docs/adr/0000-index.md)

<details><summary>stdio</summary>

For a local client, stdio avoids operating an HTTP server. A remote client would need another transport.

[Inspect code](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/src/underwriting_tools/mcp_server/server.py)

</details>

<details><summary>Read-only access</summary>

The client reads data. Creating a transaction would require a separate authorization path.

[Inspect code](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/src/underwriting_tools/mcp_server/server.py)

</details>

<details><summary>Authorization</summary>

Checking both name and scope limits which tools a caller can use. The mapping needs maintenance.

[Inspect code](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/src/underwriting_tools/security/authz.py)

</details>

<details><summary>Typed contracts</summary>

Upstreams can add fields. A schema stabilizes the interface but needs updates when required data changes.

[Inspect code](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/src/underwriting_tools/domain/geocode.py)

</details>

<details><summary>Cache Redis</summary>

Caching avoids repeat reads. Expiration controls how long stale data can remain visible.

[Inspect code](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/src/underwriting_tools/infrastructure/cache.py)

</details>

<details><summary>Local screening</summary>

A local service limits third-party transfers of names. Its index and availability require maintenance.

[Inspect code](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/src/underwriting_tools/infrastructure/yente.py)

</details>

<details><summary>Output channels</summary>

Two formats improve compatibility. A host forwarding both pays twice for part of its context.

[Inspect code](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/src/underwriting_tools/security/pipeline.py)

</details>

## Why an MCP server? (the real problem it solves)

### Without it: you keep rewriting the same thing

Every new agent (quoting, claims, compliance...) needs the **same building blocks**: geocode an
address, find a company, handle network errors, cache, respect rate limits. Without a shared
server, you **copy this code into every project**. The result: versions that drift apart, a bug
fixed in one place but not the others, and no one knows which is the "right" version.

With an MCP server: **you write it once, everyone uses it.** A bug fixed = fixed everywhere. A tool
improved = improved for every agent. (This is the *"don't repeat yourself"* principle.)

### Where it really pays off: at scale, for a fleet of agents

This is the key point, and it is often misunderstood. The real value of MCP is not saving tokens on
a single call (we will see below that it is sometimes even negative). It is a **combinatorial**
gain, which appears when an organization has **many tools** and wants an **agentic system with
several agents**.

<div class="card" data-label="Key insight">

Without MCP, the integration cost is **N tools times M agents**: each agent (quoting, claims,
compliance, fraud...) rewrites access to each tool. With several models (Claude, GPT, Mistral...),
it becomes **N times M times K**.

With MCP, it is **N plus M**: each tool is written **once**, and all agents and all models plug
into it through the same standard contract.

</div>

Honest consequence: for **a single tool and a single agent**, an MCP server is almost
over-engineering. But for a **fleet of agents sharing a catalog of tools**, it becomes the
foundation: the more tools and agents there are, the stronger the gain (reuse, consistency, and a
single security door to watch instead of ten).

### MCP rather than a "classic" API

An API is made for **applications** (and developers). MCP is made for **AI agents**: it is a
**standard**.

> Consequence: the **same** MCP server works with different agents and different models (Claude,
> GPT, Mistral...), with no rewiring. You do not redo the integration for each new assistant.

### A single place for security and authentication

Who is allowed to call which tool? How many calls per minute? What traces to keep? And when you
need **keys/credentials** to access a system, where do you store them safely?

<div class="card" data-label="Key insight">

With an MCP server, all of this is **centralized in one place**: authorizations, limits, audit
log, and secret management, instead of being **scattered (and duplicated) across every
application**, which multiplies the risk of a leak.

**You secure one door, not ten.**

</div>

## Why this is not just "plugging in an API"

### 1. APIs speak "human", not "AI"

A classic API returns long, technical responses, designed for developers. Feeding that raw to an
AI is expensive and error-prone. My server **translates** these responses into clean, typed,
minimal data: exactly what the agent needs, and nothing more.

### 2. Saving "tokens" (so, money)

An AI charges by the *token* (a piece of text): the larger the context, the more it costs. I
**measured** the raw response of a public API against the minimized response returned by the tool
(tokenizer `o200k_base`, real responses):

| Tool | Direct API (raw) | MCP tool (minimized) | Delta |
|------|---------------:|-------------:|------:|
| Geocoding (real BAN) | 220 | 66 | **−70%** |
| Sanctions (`screen_entity`) | 183 | 87 | **−52%** |
| FX (`fx_convert`, real) | 29 | 60 | **+107%** |

![Measured token comparison: geocoding −70%, sanctions −52%, FX +107%](/underwriting-data-tools/proof/tokens-table.png)

Honesty: this only saves if the raw data is large. For geocoding and sanctions, the agent only
sees the useful fields and the gain is clear. For FX, the API is already tiny and our result adds
provenance (source, timestamp): there, the real value is not cost but **reliability** and
**determinism**.

### 3. Security first

<div class="card" data-label="Key insight">

**Core principle: the AI can *propose* an action, but a deterministic piece of software *decides*
whether it is allowed.** Concretely:

- everything is denied by default (*deny-by-default*);
- sanctions checks produce an **alert for a human**, never an automatic decision;
- screening uses local services, while public tools can send requests to approved hosts.

</div>

### 4. Compliance, at the right layer

Insurance = a regulated sector. This component respects **GDPR** and **anti-money-laundering
(AML)**. The *AI Act* applies to the agents that *will use* these tools, not to this technical
building block, which contains no AI.

## Measured results

Server tests check the exposed operations. Security tests also exercise denial paths. The token comparison separately measures raw payloads and normalized results.

<figure class="chart"><b>BAN geocoding · response tokens</b>
<div>API<span><i style="width:100.0%"></i></span><strong>220</strong></div>
<div>MCP<span><i style="width:30.0%"></i></span><strong>66</strong></div>
<figcaption>On the measured FX response the count rises from 29 to 60 tokens. Tool discovery and model calls are excluded.</figcaption></figure>

[See measurements](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/bench/direct-api-vs-mcp.md) · [Evaluation diagram](#arch-evaluation)

## Security and oversight

Access checks bind a tool to a scope. Public requests are restricted to approved HTTPS destinations. A screening alert calls for human review.

[Explore the controls](#arch-security)

## Observability

To investigate a rejection, I read the decision, outcome and latency in the JSON record on stderr. A SHA-256 digest lets me compare arguments without writing their raw contents into this event.

[Implementation](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/src/underwriting_tools/security/pipeline.py)

## Testing and continuous integration

CI also checks typing and style. Separate workflows cover security and the dependency supply chain. These tests exercise the server without asking a model to select tools.

[GitHub Actions](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/.github/workflows/ci.yml) · [Tests](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/tests/security/test_pipeline.py)

<details><summary>Run the offline test</summary>

<div data-file="tests/security/test_pipeline.py">

```bash
uv run pytest -q tests/security/test_pipeline.py
```

</div>

</details>

### How it is built (no jargon)

Like real enterprise software, not a demo:

- a clear, testable architecture (*hexagonal*);
- more than **100 automated tests** that run on every change;
- continuous integration: code quality, typing, tests, security scanning, dependency inventory;
- decisions documented and verified in code.

![The test suite: 106 tests passing](/underwriting-data-tools/proof/tests-terminal.png)

## What I take away from it

The difference between "knowing how to call an AI" and being an **AI engineer** is everything
around it: who is allowed to do what, which data, at what cost, with what evidence, and how to
contain a manipulated agent. That is where AI, software engineering, cybersecurity and FinOps
converge.
