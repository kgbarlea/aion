# Aion Roadmap

This document tracks where Aion has been, where it is now, and where it is going.

It is a living document — updated as milestones are reached and priorities shift. If you want to contribute to any of these milestones, see [CONTRIBUTING.md](CONTRIBUTING.md).

---

## Guiding Philosophy

> *"It's not about the LLM model. It's about the framework around it."*

Aion is the SE discipline layer the entire vibe-coding ecosystem is missing.

It operates in two modes from the same core engine:

- **Build Mode** — Start from scratch with software engineering discipline baked in from day one
- **Rescue Mode** — Wrap any existing vibe-coded app and enforce SE discipline retroactively

Both modes serve the same three users: non-technical founders, technical founders, and developers who want SE guardrails on AI-generated code.

Every decision on this roadmap serves one goal: making AI-generated applications survive and thrive long-term. We build what is needed now. We do not build what is speculative.

---

## The Full Architecture

```
┌─────────────────────────────────────────────────────┐
│                      AION                            │
│                                                     │
│   BUILD MODE                    RESCUE MODE         │
│   Start from scratch            Wrap existing app   │
│   SE discipline from day 1      SE discipline       │
│                                 enforced retro      │
│                                                     │
│  ┌───────────────────────────────────────────────┐  │
│  │              SHARED CORE ENGINE               │  │
│  │                                               │  │
│  │  Layer 6: Project Scaffolder   ← Planned      │  │
│  │  Layer 5: Code Archaeologist   ← Planned      │  │
│  │  Layer 4: Principle Checker    ← Planned      │  │
│  │  Layer 3: Master Agent         ← Planned      │  │
│  │  Layer 2: Self-Improving Loop  ← Built        │  │
│  │  Layer 1: Persistent Memory    ← Built        │  │
│  └───────────────────────────────────────────────┘  │
│                                                     │
│  OUTPUT:                                            │
│  · Complete deployable application                  │
│  · Production-grade code with full documentation   │
│  · Self-healing codebase maintained over time       │
└─────────────────────────────────────────────────────┘
```

---

## User Experience by Audience

| User | Build Mode | Rescue Mode |
|------|-----------|-------------|
| **Non-technical founder** | Describes app in plain English, Aion builds it with SE discipline | Pastes GitHub link, Aion diagnoses and fixes it automatically |
| **Technical founder** | Describes app, reviews Blueprint before build starts | Reviews Rescue Plan, approves fixes one by one |
| **Developer** | Full control over Blueprint, SE rules configurable | Deep dive into drift reports and ADRs |

---

## Milestone Overview

```
Phase 1: Foundation            ██████████ Complete
Phase 2: Hardening             ████░░░░░░ In Progress
Phase 3: Master Agent          ░░░░░░░░░░ Planned (Q3 2026)
Phase 4: Principle Checker     ░░░░░░░░░░ Planned (Q3 2026)
Phase 5: Code Archaeologist    ░░░░░░░░░░ Planned (Q4 2026)
Phase 6: Project Scaffolder    ░░░░░░░░░░ Planned (Q4 2026)
Phase 7: Dashboard & UX        ░░░░░░░░░░ Planned (Q4 2026)
Phase 8: Aion Cloud            ░░░░░░░░░░ Planned (2027)
```

---

## Phase 1 — Foundation ✅ Complete

The core architecture is established and working as a functional prototype.

### Layer 1: Persistent Memory
- [x] SQLite database with FTS5 full-text search
- [x] Two-tier memory: JSON session memory + SQLite long-term memory
- [x] Basic recall and search functionality
- [x] Memory write on agent action

### Layer 2: Self-Improving Loop
- [x] Autonomous code evaluation
- [x] Automatic merge of improved code versions
- [x] Autonomous package installation from WebUI
- [x] Sandboxed execution environment

---

## Phase 2 — Hardening 🔧 In Progress

Making the foundation production-reliable before building on top of it.

### Layer 1 Hardening
- [x] FTS5 search operational
- [ ] Workspace file output path resolution *(active bug fix)*
- [ ] Concurrency safety for multi-agent writes
- [ ] Memory pruning and retention strategy
- [ ] Memory poisoning prevention
- [ ] Unit test coverage for all memory operations

### Layer 2 Hardening
- [ ] Regression detection before merging improvements
- [ ] Rollback mechanism for failed merges
- [ ] Autonomous skill creation (beyond package installation)
- [ ] Integration tests for the full self-improving loop

### Security Hardening
- [ ] Multi-user isolation (user_id scoping across all SQLite tables)
- [ ] Network sandboxing (allowlist/blocklist via network_policy.py)
- [ ] Memory isolation between users (FTS5 search scoped by user_id)
- [ ] SINGLE_USER_MODE backward compatibility preserved

**Target completion: Q3 2026**

---

## Phase 3 — Master Agent 📋 Planned

Layer 3 turns Aion from a fixer into a Caretaker. It is the foundation that
both the Code Archaeologist (Layer 5) and Project Scaffolder (Layer 6) depend on.

### Blueprint Generation
- [ ] Parse codebase into a Living System Map
- [ ] Detect modules, dependencies, and their relationships
- [ ] Auto-update Blueprint when codebase changes
- [ ] Export Blueprint as human-readable Markdown

### Architectural Decision Records (ADRs)
- [ ] ADR format design and schema
- [ ] Automatic ADR generation from agent decisions
- [ ] ADR search and retrieval via memory layer
- [ ] ADR conflict detection ("this decision contradicts a previous one")

### Drift Detection
- [ ] Compare current codebase state against Blueprint
- [ ] Flag files and functions that have drifted
- [ ] Generate drift report with specific locations and severity
- [ ] Alert system for critical drift

**Target completion: Q3 2026**

---

## Phase 4 — Principle Checker 📋 Planned

Layer 4 is the automated judge, jury, and quality enforcer. Runs at every
code generation step — not just at review time.

### SE Guardrail Engine
- [ ] Before writing a function: check if it already exists (DRY)
- [ ] Before creating a file: check if it belongs in the architecture (SRP)
- [ ] Before merging: run full Principle Checker gate
- [ ] Every decision logged to memory with reason

### Static Analysis Integration
- [ ] `pylint` integration with configurable thresholds
- [ ] `radon` complexity scoring per function and file
- [ ] `bandit` security scanning on all agent-generated code
- [ ] Unified score aggregation across all three tools

### LLM-Based Deep Analysis
- [ ] Prompt design for deeper violation detection (beyond static tools)
- [ ] Detection of: functions doing too many things, unclear naming, missing error handling
- [ ] Confidence scoring for LLM-detected violations
- [ ] False positive reduction mechanism

### Refactor Prescription Engine
- [ ] Generate exact, actionable fix instructions per violation
- [ ] Prioritize prescriptions by severity and impact
- [ ] One-click auto-apply for safe refactors
- [ ] Human-review queue for complex refactors

### Enforcement Gate
- [ ] Configurable principle threshold (what score triggers rejection?)
- [ ] Block merges that fail the threshold
- [ ] Override mechanism for maintainers
- [ ] Audit log of all enforcement decisions

**Target completion: Q3 2026**

---

## Phase 5 — Code Archaeologist 📋 Planned *(Rescue Mode)*

Layer 5 enables Rescue Mode — Aion ingests any existing vibe-coded codebase
and produces a full diagnosis and ordered fix plan with zero breaking changes.

### Codebase Ingestion
- [ ] Accept GitHub URL, local path, or ZIP upload
- [ ] Parse all files into a structured representation
- [ ] Detect language, framework, and dependency graph
- [ ] Identify entry points, routes, models, and services

### Reverse Blueprint Generation
- [ ] Generate a Blueprint from existing code (not from a plan)
- [ ] Map what the code *actually* does vs what it *should* do
- [ ] Identify undocumented dependencies and hidden coupling
- [ ] Export reverse Blueprint as Markdown for human review

### SE Health Scoring
- [ ] Score the codebase on all SE principles immediately
- [ ] Produce a plain-English Health Report per file and overall
- [ ] Rank violations by severity and fix complexity
- [ ] Estimate effort required to reach production-grade quality

### Rescue Plan Generator
- [ ] Produce an ordered fix list with zero breaking changes guaranteed
- [ ] Each fix item includes: what, why, how, and estimated effort
- [ ] Group fixes by layer (quick wins, structural, architectural)
- [ ] Export Rescue Plan as Markdown or interactive dashboard

### Guided Rescue Execution
- [ ] Execute fixes one at a time with human approval gate
- [ ] Run Principle Checker after every fix to confirm improvement
- [ ] Update Blueprint after each approved fix
- [ ] Log every rescue action to memory layer with full ADR

**Target completion: Q4 2026**

---

## Phase 6 — Project Scaffolder 📋 Planned *(Build Mode)*

Layer 6 enables Build Mode — Aion builds new apps from plain English
with SE discipline enforced from the very first line of code.

### Natural Language Project Definition
- [ ] Accept plain English app description from any user type
- [ ] Ask clarifying questions to resolve ambiguities
- [ ] Produce a structured Project Brief for human approval
- [ ] Support templates: web app, API, data pipeline, CLI tool

### Blueprint-First Build Process
- [ ] Generate full project Blueprint BEFORE writing any code
- [ ] Blueprint includes: folder structure, modules, data models, API contracts
- [ ] Human reviews and approves Blueprint before build starts
- [ ] Blueprint locked as the source of truth for the entire build

### SE-Disciplined Code Generation
- [ ] Generate code module by module, Blueprint-guided
- [ ] Principle Checker runs after every generated module
- [ ] No module proceeds until it passes the SE gate
- [ ] ADR created automatically for every architectural decision

### Project Scaffold Output
- [ ] Complete folder structure with all files in place
- [ ] requirements.txt / package.json with pinned versions
- [ ] .env.example with all required variables documented
- [ ] README.md auto-generated from the Blueprint
- [ ] Full test suite scaffolded alongside the code
- [ ] GitHub Actions CI/CD pipeline included

### Deployment Readiness
- [ ] Dockerfile generated and validated
- [ ] Environment-specific configs (dev, staging, prod)
- [ ] Security checklist verified before handoff
- [ ] One-click deploy to common platforms (Railway, Render, Fly.io)

**Target completion: Q4 2026**

---

## Phase 7 — Dashboard & UX 📋 Planned

Making Aion accessible to all three user types via a NiceGUI dashboard.

### Mode Selector
- [ ] Clear Build Mode vs Rescue Mode entry point
- [ ] Guided onboarding flow for non-technical users
- [ ] Advanced mode for developers with full config access

### Health Dashboard
- [ ] Traffic-light health score (Stability / Speed / Wallet)
- [ ] Real-time status of all six layers
- [ ] Alert feed for drift, violations, and failed improvements
- [ ] Historical health score trend chart

### Memory Timeline
- [ ] Searchable timeline of all agent actions
- [ ] Filter by date, type, severity, and outcome
- [ ] Export memory entries to Markdown or CSV
- [ ] Visual diff of before/after code changes

### Quality Report
- [ ] Plain-English summary of Principle Checker findings
- [ ] "Aion found 3 duplicated logic blocks and cleaned them up"
- [ ] One-click fix interface for approved refactors
- [ ] Weekly quality trend report

### Blueprint Viewer
- [ ] Visual map of the codebase architecture
- [ ] Drift highlighted in red on the map
- [ ] ADR timeline alongside the Blueprint
- [ ] One-click Blueprint update when drift is intentional

### Rescue Mode UI
- [ ] Codebase upload / GitHub URL input
- [ ] Health score displayed immediately after ingestion
- [ ] Rescue Plan presented as an interactive checklist
- [ ] Progress tracker as fixes are applied

**Target completion: Q4 2026**

---

## Phase 8 — Aion Cloud 📋 Planned

The hosted SaaS version of Aion for non-technical founders and small teams.

### Infrastructure
- [ ] Multi-tenant architecture with full user isolation
- [ ] One-click deployment from GitHub repo
- [ ] Automatic updates when Aion Core releases
- [ ] 24/7 monitoring and uptime alerts

### Team Features
- [ ] Multi-user access with role permissions
- [ ] Shared memory and Blueprint across team members
- [ ] Comment and annotation system on quality reports
- [ ] Team-level drift and health dashboards

### Billing & Accounts
- [ ] Stripe integration for subscription management
- [ ] Three tiers: Starter ($29/mo), Pro ($59/mo), Team ($99/mo)
- [ ] Usage-based billing for API calls (optional add-on)
- [ ] 14-day free trial, no credit card required

### Enterprise Features
- [ ] Self-hosted deployment with Enterprise license
- [ ] SSO (Single Sign-On) integration
- [ ] Compliance reporting (SOC2-ready audit logs)
- [ ] Dedicated support and SLA guarantees
- [ ] Custom model integration (bring your own LLM)

**Target completion: 2027**

---

## Funding Milestones

| Milestone | Status | Notes |
|-----------|--------|-------|
| GitHub Sponsors setup | 📋 Planned | After public repo launch |
| Sentient Foundation grant | 📋 Planned | After Phase 2 complete + demo video |
| Mozilla Builders grant | 📋 Planned | When next cohort opens |
| GitHub Accelerator | 📋 Planned | Apply Jan/Feb 2027 |
| Anthropic / OpenAI API credits | 📋 Planned | Apply as open-source maintainer |

---

## What We Will Not Build

To keep Aion focused, the following are explicitly out of scope:

- **A new LLM** — Aion wraps existing models; it does not replace them
- **A code editor or IDE** — Aion is infrastructure, not a development environment
- **A deployment platform** — Aion monitors and improves apps; it does not host them (except via Aion Cloud, which uses existing infrastructure)
- **Framework-specific plugins** — Aion is framework-agnostic by design
- **A project management tool** — Aion manages code quality, not tasks or sprints

---

## How to Influence the Roadmap

The roadmap is shaped by:

1. **Real user problems** — If you are building with Aion and hitting a wall, open an issue
2. **Contributor interest** — If many contributors want to build something, it moves up
3. **Grant requirements** — Funding may accelerate specific phases
4. **Community discussions** — Join the [Discussions](https://github.com/kgbarlea/aion/discussions) tab

Open a [Feature Request issue](https://github.com/kgbarlea/aion/issues) to propose additions.

---

## Changelog

| Date | Milestone |
|------|-----------|
| Q2 2026 | Layer 1 (Persistent Memory) — functional prototype complete |
| Q2 2026 | Layer 2 (Self-Improving Loop) — functional prototype complete |
| Q2 2026 | Autonomous package installation — working |
| Q2 2026 | Vision expanded: Build Mode + Rescue Mode |
| Q2 2026 | Public GitHub repo launched as Aion |

---

*Last updated: June 2026*
*Maintained by [@kgbarlea](https://github.com/kgbarlea)*
