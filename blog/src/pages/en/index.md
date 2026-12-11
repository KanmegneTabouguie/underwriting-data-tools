---
layout: ../../layouts/Post.astro
title: "Giving an AI agent tools it can actually use"
description: "An MCP server for insurance, explained simply: safe, cheap and reliable access to data (addresses, companies, sanctions)."
---

<p class="tag">AI Engineering</p> <p class="tag">Insurance</p>

# Giving an AI agent tools it can actually use

<p class="lead">I built an "MCP server": a bridge between an AI agent and the real world
(addresses, companies, sanctions). Here is why this is not just "plugging in an API",
explained simply, for everyone.</p>

## The problem, in one sentence

An AI agent can **talk**, but it cannot **do** anything on its own. To help an insurer, it has to
be able to verify an address, find a company, or check whether a client appears on a sanctions
list. So it needs **tools**.

## What is an "MCP server"?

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

<div class="card">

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

<div class="card">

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

<div class="card">

**Core principle: the AI can *propose* an action, but a deterministic piece of software *decides*
whether it is allowed.** Concretely:

- everything is denied by default (*deny-by-default*);
- sanctions checks produce an **alert for a human**, never an automatic decision;
- personal data does not leave the machine (GDPR).

</div>

### 4. Compliance, at the right layer

Insurance = a regulated sector. This component respects **GDPR** and **anti-money-laundering
(AML)**. The *AI Act* applies to the agents that *will use* these tools, not to this technical
building block, which contains no AI.

## How it is built (no jargon)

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

**Next step:** an agent that actually uses these tools.
