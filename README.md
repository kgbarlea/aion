# Aion 🧠

> **The resilience layer for AI-generated applications.**  
> Memory. Self-healing. Architectural discipline. Built for apps that need to survive past month 3.

[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL%20v3-blue.svg)](https://www.gnu.org/licenses/agpl-3.0)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![Status: Active Development](https://img.shields.io/badge/status-active%20development-green.svg)]()

---

## The Problem

Vibe-coding — building apps entirely with AI — has a fatal flaw: **90% of AI-generated apps crash within 3 months.**

Why?

- **No long-term memory** — The AI forgets why it made decisions.
- **No architectural discipline** — Code that "works" but is a tangled, unmaintainable mess.
- **No automated quality control** — No one checks if the code follows basic software principles.
- **No self-healing** — When something breaks, the founder panics. The system doesn't.
- **No documentation** — The codebase becomes a city with no street signs.

Aion exists to fix all of this.

---

## What Aion Does

Aion operates in two modes from the same core engine:

- **Build Mode** — Describe an app in plain English. Aion designs it, builds it with SE discipline baked in from day one, and delivers a complete, deployable product.
- **Rescue Mode** — Paste the GitHub URL of any existing app. Aion reads the entire codebase, scores it, and upgrades it automatically. No code required.

Both modes are powered by six layers:

```
┌─────────────────────────────────────────────────┐
│                    AION                          │
│                                                 │
│  BUILD MODE                  RESCUE MODE        │
│  Start from scratch          Paste a GitHub URL │
│  SE discipline from day 1    Aion does the rest │
│                                                 │
│  ┌─────────────────────────────────────────┐   │
│  │           SHARED CORE ENGINE            │   │
│  │  Layer 6: Project Scaffolder ← [Coming] │   │
│  │  Layer 5: Code Archaeologist ← [Coming] │   │
│  │  Layer 4: Principle Checker  ← [Coming] │   │
│  │  Layer 3: Master Agent       ← [Coming] │   │
│  │  Layer 2: Self-Improving Loop ← [Built] │   │
│  │  Layer 1: Persistent Memory  ← [Built]  │   │
│  └─────────────────────────────────────────┘   │
└─────────────────────────────────────────────────┘
```

### Layer 1 — Persistent Memory ✅
- Stores everything the agent has done in a **SQLite database with FTS5 full-text search**
- Two-tier memory: JSON for the current session, SQLite for long-term recall
- Ask "What broke last September?" — Aion remembers instantly

### Layer 2 — Self-Improving Loop ✅
- Automatically tests, evaluates, and merges better versions of its own code
- Your app doesn't just stay alive — it gets better over time
- Unrestricted package access, sandboxed and safe

### Layer 3 — Master Agent 🔧 *(In Development)*
- Acts as the Architect, Librarian, and Quality Assurer
- Maintains a **Living System Map** (Blueprint) of the entire codebase
- Documents *why* decisions were made (Architectural Decision Records)
- Detects **Architectural Drift** — code that no longer matches the plan

### Layer 4 — Principle Checker 🔧 *(In Development)*
- Runs static analysis (pylint, radon, bandit) to catch complexity, duplication, and security risks
- Uses an LLM to catch deeper violations ("This function does too many things")
- Generates **Refactor Prescriptions** — exact instructions on how to fix the code
- Rejects code that doesn't pass the principle threshold

### Layer 5 — Code Archaeologist 📋 *(Planned — Rescue Mode)*
- Ingests any codebase from a GitHub URL, local path, or ZIP upload
- Reverse engineers a full Blueprint from existing code
- Scores the codebase on SE principles and produces a plain-English Health Report
- Generates an ordered Rescue Plan with zero breaking changes guaranteed

### Layer 6 — Project Scaffolder 📋 *(Planned — Build Mode)*
- Accepts a plain English app description from any user type
- Generates a full Blueprint before writing a single line of code
- Builds the app module by module with the Principle Checker running at every step
- Delivers a complete, production-ready project including tests, Dockerfile, and CI/CD

---

## Architecture

Aion is built on a forked and heavily extended version of [NanoBot](https://github.com/original/nanobot), with the following additions:

- Two-tier memory system (session JSON + persistent SQLite/FTS5)
- Self-improving autonomous refactor loop
- Autonomous package installation during live sessions
- Foundation for the Master Agent and Principle Checker

The LLM is just the brain. Aion is the **nervous system, skeleton, immune system, and memory palace** that turns a chaotic genius into a reliable employee.

---

## Quickstart

### Requirements

- Python 3.10+
- SQLite 3.35+ (with FTS5 support)
- An OpenRouter API key (or compatible LLM provider)

### Installation

```bash
# Clone the repo
git clone https://github.com/kgbarlea/aion.git
cd aion

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
cp .env.example .env
# Edit .env with your API keys and workspace path
```

### Configuration

```env
# .env
OPENROUTER_API_KEY=your_key_here
WORKSPACE_PATH=/path/to/your/workspace
MEMORY_DB_PATH=./memory/aion.db
MODEL=nvidia/llama-3.1-nemotron-70b-instruct
```

### Run

```bash
python main.py
```

Access the WebUI at `http://localhost:7860`

---

## Roadmap

| Milestone | Status | Target |
|-----------|--------|--------|
| Persistent Memory (SQLite + FTS5) | ✅ Complete | — |
| Self-Improving Loop | ✅ Complete | — |
| Autonomous Package Installation | ✅ Complete | — |
| Workspace File Output | 🔧 In Progress | Q3 2026 |
| Master Agent (Blueprint + ADRs) | 📋 Planned | Q3 2026 |
| Principle Checker (SOLID enforcement) | 📋 Planned | Q4 2026 |
| NiceGUI Dashboard | 📋 Planned | Q4 2026 |
| Aion Cloud (hosted SaaS) | 📋 Planned | 2027 |

---

## Business Model

Aion is **open core**:

| Tier | Description | Price |
|------|-------------|-------|
| **Aion Core** | Full open-source codebase. Self-host everything. | Free (AGPL-3.0) |
| **Aion Cloud** *(Coming)* | Hosted version with dashboard, one-click deploy, team collaboration, 24/7 monitoring. | $29–$99/month |
| **Aion Enterprise** *(Coming)* | Custom deployment, SSO, compliance, SLA guarantees. | Custom pricing |

The AGPL license ensures that anyone running Aion as a network service must open-source their modifications — or use our commercial tier.

---

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting a PR.

```bash
# Run tests
python -m pytest tests/

# Lint
pylint aion/

# Check for security issues
bandit -r aion/
```

Areas where help is most needed:
- Master Agent design and implementation
- Principle Checker rule definitions
- Test coverage for the memory layer
- Documentation and examples

---

## Why AGPL?

The AGPL license means:
- Anyone can use, study, modify, and distribute Aion freely
- Anyone who runs Aion as a **network service** must release their modifications
- Commercial users who want to keep modifications private can use the Enterprise tier

This protects the open-source community while enabling a sustainable business.

---

## Products Built with Aion

Aion is not just a framework — it powers real products.

| Product | What It Does | Status |
|---------|-------------|--------|
| **[Aion Finance](https://github.com/kgbarlea/aion-finance)** | AI-powered financial intelligence terminal. Paste any financial app's GitHub URL — Aion reads the codebase, scores it, and upgrades it automatically. No code required. | 🔧 In Development |

> Aion Finance is the first demonstration of Aion in production. A non-technical user pastes a GitHub URL, Aion analyses the entire codebase, produces a plain-English health report, and upgrades the app automatically. One URL in. A better app out.

More Aion-powered products are planned as the framework matures.

---

## The Vision

> *"It's not about the LLM model. It's about the framework around it."*

Every vibe-coded app that survives past month 3 is a testament to this work.  
Every founder who doesn't wake up to a 500 error is a victory.  
Every contributor who joins this repo is proof the mission is real.

---

## License

Copyright (C) 2026 Lionel Barlea  
Licensed under the [GNU Affero General Public License v3.0](LICENSE)

---

## Links

- 🐛 [Issues](https://github.com/kgbarlea/aion/issues)
- 💬 [Discussions](https://github.com/kgbarlea/aion/discussions)
- 📖 [Documentation](https://github.com/kgbarlea/aion/wiki) *(Coming)*
- ❤️ [Sponsor this project](https://github.com/sponsors/kgbarlea) *(Coming)*
