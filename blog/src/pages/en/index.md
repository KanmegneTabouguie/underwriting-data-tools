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

I used `o200k_base` to compare the size of raw and normalized responses. The geocoding and FX examples use live API responses. The sanctions example uses a local yente test fixture. These counts cover a single result before the host decides what to send to a model.

| Tool | Direct API (raw) | MCP tool (minimized) | Delta |
|------|---------------:|-------------:|------:|
| Geocoding (real BAN) | 220 | 66 | **−70%** |
| Sanctions (`screen_entity`) | 183 | 87 | **−52%** |
| FX (`fx_convert`, real) | 29 | 60 | **+107%** |

![Measured token comparison: geocoding −70%, sanctions −52%, FX +107%](/underwriting-data-tools/proof/tokens-table.png)

The FX tool adds a source, a timestamp and typed fields to a small response. I kept that extra information because it lets an underwriter trace the conversion. For geocoding, I saved 154 tokens by filtering the response. A Python function could perform the same filtering.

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

### Why keep MCP if tool definitions cost tokens?

My server exposes eight read-only tools. With MCP, several assistants can reuse one tool contract, one authorization check and one audit trail. When an upstream API changes, I can update its adapter in one place. **The protocol gives me reuse. The amount of data I send to the model determines the token cost.**

I track three costs separately.

| What enters the model context? | What can I change? |
| --- | --- |
| Tool names, descriptions and argument schemas | Shorten schemas and offer only relevant tools. |
| Results and intermediate state | Keep useful fields and citations. Avoid forwarding both text and structured copies. |
| Repeated turns and generated output | Run predictable sequences in application code. Count retries and generated code too. |

### What the Quote Assistant sends on each turn

The MCP client can discover tools once per connection. The [Quote Assistant’s model adapter](https://github.com/KanmegneTabouguie/quote-assistant/blob/main/src/quote_assistant/infrastructure/litellm_llm.py) still sends the selected definitions on **each model request**. It summarizes which fields are complete, unresolved or missing. A request without a company name or identifier never offers company lookup.

Here is the [measured tool payload](https://github.com/KanmegneTabouguie/quote-assistant/blob/main/bench/TOKENS.md) for a quote that initially needs all five business tools. Trimming the schemas alone reduced the estimate from **778 to 486 tokens per turn**, a 38% drop.

| Fields verified | Business tools offered | Estimated schema tokens |
| ---: | ---: | ---: |
| 0 | 5 | 486 |
| 1 | 4 | 386 |
| 2 | 3 | 320 |
| 3 | 2 | 256 |
| 4 | 1 | 162 |
| 5 | 0 | 43 |

The last 43 tokens describe the finish action. These estimates use `o200k_base`. The provider’s billed usage can differ. Adding these figures to the raw response sizes above would mix two different experiments.

### Cloudflare Code Mode and the limits of eager loading

[Cloudflare estimates](https://blog.cloudflare.com/code-mode-mcp/) that exposing more than 2,500 API endpoints individually would require about **1.17 million input tokens** for definitions. Its MCP server exposes two tools, `search()` and `execute()`, in roughly **1,000 tokens**. The model discovers operations on demand and writes JavaScript that runs in an isolated Worker. One execution can follow pagination, chain requests and return a small result.

That **99.9% reduction** concerns Cloudflare’s tool definitions. A complete task also consumes tokens for search results, generated code and subsequent turns. Cloudflare’s numbers and my five-tool estimates come from different workloads.

**For eight tools, I’d keep explicit calls.** They make it easy to inspect each operation and enforce its permissions. For a predictable sequence, I’d first test a composite `verify_company()` operation. Python could coordinate company lookup, legal entity identification and screening while checking permissions and logging each step. The application would still enforce mandatory checks.

### When would I switch to Code Mode?

**I’d keep MCP and change how the model uses it.** There’s no magic tool count. Even eight tools could justify a pilot if the same task repeatedly sends large intermediate results back to the model.

| What I see in the traces | What I’d try first |
| --- | --- |
| Unused schemas consume more input tokens than the request and its evidence combined. | Load only relevant definitions on demand. |
| The same sequence of calls repeats across quotes. | Put that sequence in a tested Python function. |
| The next query depends on earlier results, and the model spends several turns paging, filtering or joining records. | Pilot Code Mode on that workflow. |

Imagine an underwriter checking a group of subsidiaries across several registries. If the number of pages and follow-up queries varies by company, one sandboxed program could collect the records, match identifiers and return only discrepancies with their sources. I’d measure how many model turns and intermediate tokens that saves.

**I’d adopt it for that workflow only if** repeated trials beat the best simpler option on cost per successful task or 95th-percentile latency, without lowering the success rate or citation accuracy. I’d include code generation, retries and sandbox costs. The application must still enforce mandatory screening, network and execution limits, permissions and an audit record for each operation. If any of those checks fail, I’d keep the current path.

<details><summary>How I would compare six architectures</summary>

I would run the same cases repeatedly with the same model, permissions and required evidence. The six variants would be direct API integration, full MCP schemas, trimmed schemas with filtering, on-demand discovery, composite tools and Code Mode.

I would report **cost per successful task** by dividing total cost across all attempts, including failures and retries, by the number of tasks that pass the same correctness and safety checks. I would also report success rate, input and output tokens, model turns, tool calls and latency. This comparison is a proposed experiment. I have not benchmarked Code Mode on this server.

</details>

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
