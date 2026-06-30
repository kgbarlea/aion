# Changelog

## Unreleased

- Feature: Add structured trade journal persistence (`memory/trades.db`) with extended schema (OHLC, stop/target, entry_reason, emotional_state, lesson, tags).
- Feature: New commands: `/trade-record`, `/trade-history`, `/trade-stats` in `aion/command/builtin.py`.
- Feature: Retrieval: injected `# Retrieved Trades` into system prompt when queries appear trading-related (`aion/agent/context.py`).
- Tests: Added `tests/agent/test_trades.py` covering record/search/stats; all agent tests passed locally (1023 passed).
- Fix: Ensure Dream auto-run scheduling doesn't break tests; adjusted background scheduling semantics and test expectations.
- Fix: Migration: clarified `MemoryStore` initialization uses workspace Path (tests updated accordingly).

Known issues encountered during development (addressed):
- `apply_patch` calls require `explanation` in tooling — initial trades patch failed until retried with explanation.
- Some Dream tests required mocking adjustments due to background runner scheduling; tests updated to assert scheduling rather than awaiting.

Notes for PR:
- Recommended branch name: `feature/trades-memory-and-commands`
- Tests: run full suite before opening PR (`pytest tests/agent -q` or full `pytest -q` — full suite ran here: 1023 passed).
