# Contributing to Aion

First off — thank you. Every contribution, no matter how small, moves the mission forward.

Aion exists to solve a real problem: AI-generated apps that crash and die within months. If you believe in that mission, you're in the right place.

---

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Before You Start](#before-you-start)
- [How to Contribute](#how-to-contribute)
- [Development Setup](#development-setup)
- [Git Workflow](#git-workflow)
- [Code Standards](#code-standards)
- [Areas Where Help Is Needed](#areas-where-help-is-needed)
- [Submitting a Pull Request](#submitting-a-pull-request)
- [Reporting Bugs](#reporting-bugs)
- [Suggesting Features](#suggesting-features)
- [Questions](#questions)

---

## Code of Conduct

Be respectful. Be constructive. Be patient.

This is an open-source project built by humans with limited time. Treat everyone — maintainers, contributors, and users — the way you'd want to be treated.

Harassment, discrimination, or bad-faith behavior of any kind will not be tolerated and will result in removal from the project.

---

## Before You Start

- **Check existing issues** before opening a new one. Your bug or feature may already be tracked.
- **Open an issue before a large PR.** If you plan to build something significant (a new layer, a major refactor), discuss it first. This prevents wasted effort on both sides.
- **Small PRs are easier to review.** One focused change per PR is strongly preferred over one massive PR that touches everything.

---

## How to Contribute

There are many ways to contribute beyond writing code:

- 🐛 Reporting bugs
- 📖 Improving documentation
- 🧪 Writing tests
- 💡 Suggesting features
- 🔍 Reviewing pull requests
- ⭐ Starring the repo and spreading the word

All of these matter.

---

## Development Setup

### Requirements

- Python 3.10+
- SQLite 3.35+ (with FTS5 support)
- Git
- An OpenRouter API key (or compatible LLM provider)

### Steps

```bash
# 1. Fork the repo on GitHub, then clone your fork
git clone https://github.com/YOUR_USERNAME/aion.git
cd aion

# 2. Add the upstream remote
git remote add upstream https://github.com/kgbarlea/aion.git

# 3. Create a virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 4. Install dependencies including dev tools
pip install -r requirements.txt
pip install -r requirements-dev.txt

# 5. Copy and configure environment
cp .env.example .env
# Edit .env with your API keys
```

### Verify your setup

```bash
# Run the test suite
python -m pytest tests/ -v

# Run the linter
pylint aion/

# Run the security checker
bandit -r aion/

# Run the complexity checker
radon cc aion/ -a
```

All checks should pass before you start making changes.

---

## Git Workflow

Aion uses a **commit-before-sync** workflow. This is non-negotiable to prevent lost work.

### The Rule

> **Always commit your local changes before fetching, merging, or rebasing from upstream.**

### Step-by-step

```bash
# 1. Start a new feature branch from main
git checkout main
git checkout -b feature/your-feature-name

# 2. Make your changes, then commit BEFORE syncing
git add .
git commit -m "feat: describe what you changed"

# 3. Fetch upstream changes
git fetch upstream

# 4. Rebase your feature branch on top of upstream main
git rebase upstream/main

# 5. Resolve any conflicts, then push
git push origin feature/your-feature-name

# 6. Open a Pull Request on GitHub
```

### Branch naming

| Type | Format | Example |
|------|--------|---------|
| Feature | `feature/short-description` | `feature/master-agent-blueprint` |
| Bug fix | `fix/short-description` | `fix/workspace-file-output` |
| Documentation | `docs/short-description` | `docs/memory-layer-guide` |
| Tests | `test/short-description` | `test/fts5-search-coverage` |
| Refactor | `refactor/short-description` | `refactor/self-improving-loop` |

---

## Code Standards

Aion enforces these principles on all code — including contributions.

### Style

- Follow **PEP 8** for all Python code
- Maximum line length: **100 characters**
- Use **type hints** on all function signatures
- Write **docstrings** for all public functions and classes

```python
# Good
def store_memory(entry: str, tags: list[str] = None) -> bool:
    """
    Store an entry in the long-term SQLite memory.

    Args:
        entry: The text content to store.
        tags: Optional list of tags for categorization.

    Returns:
        True if stored successfully, False otherwise.
    """
    ...

# Bad
def store_memory(entry, tags=None):
    ...
```

### Principles (enforced by Principle Checker — Layer 4)

All contributions must follow these software development principles:

| Principle | What It Means for Your Code |
|-----------|---------------------------|
| **SRP** (Single Responsibility) | Each function does one thing. Each class has one reason to change. |
| **DRY** (Don't Repeat Yourself) | No duplicated logic. Extract shared code into utilities. |
| **KISS** (Keep It Simple) | Prefer the simple solution. Complexity must justify itself. |
| **YAGNI** (You Aren't Gonna Need It) | Don't build features "for later." Build what's needed now. |
| **Security** | No hardcoded secrets. Validate all inputs. Handle all exceptions. |

### Complexity limits

- Cyclomatic complexity per function: **≤ 10**
- Function length: **≤ 50 lines** (aim for less)
- File length: **≤ 500 lines**

Check your complexity before submitting:

```bash
radon cc aion/ -a --min B
```

A grade of **A or B** is required. C or below will be flagged in review.

### Tests

- Every new function needs at least one test
- Bug fixes must include a regression test
- Target: **80%+ test coverage** on new code

```bash
# Run tests with coverage report
python -m pytest tests/ --cov=aion --cov-report=term-missing
```

---

## Areas Where Help Is Needed

These are the highest-priority areas right now:

### 🏛️ Master Agent (Layer 3) — High Priority
- Blueprint generation: parsing a codebase into a Living System Map
- Architectural Decision Record (ADR) format design
- Drift detection: comparing current code state to the Blueprint

### ⚖️ Principle Checker (Layer 4) — High Priority
- Refactor Prescription generator (translating tool output into actionable fix instructions)
- LLM-based deeper violation detection (beyond what static tools catch)
- Threshold configuration system (what score triggers a rejection?)

### 🧠 Memory Layer (Layer 1) — Medium Priority
- Concurrency safety for multi-agent writes
- Memory pruning/retention strategy for long-running deployments
- Memory poisoning prevention

### 🔄 Self-Improving Loop (Layer 2) — Medium Priority
- Regression detection before merging "improvements"
- Rollback mechanism when a merged change breaks something

### 🧪 Tests — Always Needed
- Coverage for the FTS5 search layer
- Integration tests for the self-improving loop
- End-to-end tests for agent → memory → recall flows

### 📖 Documentation — Always Needed
- Architecture deep-dives for each layer
- Tutorials for non-technical users
- API reference documentation

---

## Submitting a Pull Request

1. Ensure all tests pass: `python -m pytest tests/ -v`
2. Ensure linting passes: `pylint aion/`
3. Ensure security check passes: `bandit -r aion/`
4. Update documentation if your change affects behavior
5. Update `ROADMAP.md` if your change completes a milestone
6. Open the PR against the `main` branch
7. Fill out the PR template completely

### PR title format

Use [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: add Blueprint generation to Master Agent
fix: resolve workspace file output path issue
docs: add memory layer architecture guide
test: add FTS5 search coverage
refactor: simplify self-improving loop merge logic
```

### What happens after you submit

- A maintainer will review within **7 days** (usually faster)
- You may be asked for changes — this is normal, not a rejection
- Once approved, your PR will be merged and you'll be credited in the changelog

---

## Reporting Bugs

Open an issue using the **Bug Report** template and include:

- **What you expected to happen**
- **What actually happened**
- **Steps to reproduce** (the more specific, the better)
- **Your environment** (OS, Python version, SQLite version, model being used)
- **Relevant logs or error output**

The more detail you provide, the faster it gets fixed.

---

## Suggesting Features

Open an issue using the **Feature Request** template and include:

- **The problem you're trying to solve** (not just the solution)
- **How you envision it working**
- **Why it belongs in Aion's core** vs. a plugin or external tool

Features that align with the 4-layer architecture and serve non-technical users are prioritized.

---

## Questions

- For usage questions: open a [Discussion](https://github.com/kgbarlea/aion/discussions)
- For bug reports: open an [Issue](https://github.com/kgbarlea/aion/issues)
- For security vulnerabilities: see [SECURITY.md](SECURITY.md) — **do not open a public issue**

---

## Recognition

Every contributor is recognized in the project changelog.  
Significant contributors may be invited as maintainers over time.

Thank you for helping build the resilience layer the AI ecosystem needs. 🧠
