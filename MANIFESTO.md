# Aion Manifesto
# For Hacker News — Show HN post
# ============================================================
# Title: Show HN: Aion – the SE discipline layer for vibe-coded apps
# ============================================================

---

## THE POST

**Show HN: Aion – I built a framework that stops AI-generated apps from dying at month 3**

I've been building with AI agents for the past two years.

Every app I built worked. For about three months.

Then something would break. The AI couldn't remember why it made a decision
six weeks ago. The codebase had become a tangle that no one — human or AI —
could safely modify. There was no documentation. No tests. No architecture.
Just a pile of code that happened to run.

I'd patch it. It would break again somewhere else. Eventually I'd abandon it
and start over.

I talked to other builders. Same story, different apps.

This is not an AI problem. The models are remarkable. This is a
**framework problem.**

The LLM is just the brain. But a brain without a skeleton, a nervous system,
an immune system, and a memory palace is not a reliable employee.
It's a genius with amnesia working in a room with no filing system.

So I built Aion.

---

**What Aion is:**

Aion is a Python-based AI agent framework that wraps any AI-generated
application with six layers of software engineering discipline:

**Layer 1 — Persistent Memory**
SQLite + FTS5. The agent remembers everything it has ever done, why it did it,
and what broke. Ask "what changed in September?" and it tells you instantly.
Status: built.

**Layer 2 — Self-Improving Loop**
The agent automatically tests, evaluates, and merges better versions of its
own code. The app doesn't just survive — it improves. Autonomous package
installation works. Workspace file output is the current active bug.
Status: built, one bug remaining.

**Layer 3 — Master Agent**
Maintains a Living Blueprint of the entire codebase. Generates Architectural
Decision Records (ADRs) automatically. Detects when the code drifts from the
plan. The codebase finally has street signs.
Status: building next.

**Layer 4 — Principle Checker**
Runs pylint, radon, and bandit on every generated file. Uses an LLM to catch
violations static tools miss. Generates exact refactor prescriptions.
Blocks merges that don't meet the threshold.
Status: planned.

**Layer 5 — Code Archaeologist (Rescue Mode)**
Paste any GitHub URL. Aion clones the repo, reads every file, reverse
engineers a Blueprint, scores the codebase on SE principles, and produces
an ordered Rescue Plan with zero breaking changes.
Status: planned.

**Layer 6 — Project Scaffolder (Build Mode)**
Describe an app in plain English. Aion generates a Blueprint first,
gets your approval, then builds module by module with the Principle Checker
running at every step. Delivers a complete project including tests,
Dockerfile, and CI/CD pipeline.
Status: planned.

---

**Why open source:**

The vibe-coding ecosystem is producing millions of apps that will silently
die inside three months. Most of their builders won't know why.

This problem needs a solution that is free, open, and available to everyone
— not locked behind a $99/month SaaS.

Aion Core is AGPL-3.0. The full framework, forever free.

Aion Cloud (hosted, with dashboard) will be the commercial layer that
funds continued development. But the engine is open.

---

**The first product:**

Aion Finance is the first app built with Aion — an AI-powered financial
intelligence terminal built on top of OpenBB. It demonstrates Rescue Mode
in practice: OpenBB's codebase went from a 6.8/10 SE health score to 9.1/10,
with a natural language interface added on top.

Non-technical users can now ask "How is Gold performing against the Dollar
this week?" and get a plain-English answer with context.

No charts to interpret. No indicators to configure. Just answers.

---

**What I'm looking for:**

Honest feedback on the architecture. Specifically:

- Is the six-layer design the right abstraction, or am I overcomplicating it?
- Has anyone solved the LLM-generated Refactor Prescription problem well?
  Getting the LLM to produce non-hallucinated, actionable fix instructions
  is harder than it sounds.
- Is AGPL the right license for this, or does it create friction I haven't
  anticipated?

GitHub: https://github.com/kgbarlea/aion

If this resonates with a problem you've hit, I'd rather have your brutal
critique than your upvote.

— Lionel

---

## POSTING INSTRUCTIONS

Title format for HN:
"Show HN: Aion – SE discipline layer for AI-generated apps (open source)"

Best time to post:
- Tuesday to Thursday
- Between 9AM and 12PM US Eastern time
- This is when HN traffic peaks and Show HN posts get the most traction

What to expect:
- First 30 minutes are critical — if it gets 5+ upvotes quickly it hits the front page
- Be online and ready to respond to every comment within minutes of posting
- HN rewards founders who engage genuinely — never defensively
- Expect skepticism — welcome it, don't fight it

How to respond to tough comments:
- "This already exists" → "Here's specifically what's different: [be precise]"
- "This won't work because X" → "You're right that X is hard. Here's how I'm approaching it."
- "Why not just use Y framework?" → "Y solves Z well. Aion is specifically for [precise gap]."
- Never say "great question" — HN culture finds it patronising

What NOT to do:
- Do not ask friends to upvote — HN detects and penalises vote rings
- Do not post and disappear — engagement in the first hour is critical
- Do not edit the title after posting — it looks suspicious
- Do not respond emotionally to negative comments

---

## COMPANION POSTS (Post these after HN gains traction)

### Reddit — r/SaaS

Title: "I built an open-source framework that stops AI-generated apps from dying"

[Same content as HN but slightly less technical. Add one line at the top:]
"If you've ever built something with AI and watched it slowly fall apart over
3 months, this is for you."

---

### Reddit — r/LocalLLaMA

Title: "Aion: a 6-layer agent framework for SE discipline on AI-generated code"

[More technical version — go deeper on the architecture, mention the
self-improving loop, the FTS5 memory layer, and the Principle Checker design.
This audience wants implementation details.]

---

### X / Twitter — #buildinpublic

```
I've been watching AI-generated apps die at month 3 for two years.

The problem isn't the model. It's the lack of:
→ Memory (why was this decision made?)
→ Architecture (what is this codebase actually doing?)
→ Discipline (who is checking the code quality?)
→ Self-healing (what happens when it breaks?)

So I built Aion. A 6-layer SE discipline framework for vibe-coded apps.

Open source. AGPL. Free forever.

github.com/kgbarlea/aion

#buildinpublic #opensource #AI #vibecoding
```

---
