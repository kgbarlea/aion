---
name: self-improvement
description: Improve and compile reusable skills from task experience, feedback, and repeated workflows.
---

# Self-Improvement Skill Compiler

This skill teaches the agent how to turn repeated or complex task experiences into reusable skills and execution blocks.

## When to use this skill

- When the agent identifies a workflow that appears more than once.
- When a task is complex enough that repeating it from scratch wastes time or increases error.
- When the user gives feedback that suggests a capability should be formalized.
- When an existing SKILL.md can be refined based on real task outcomes.

## What this skill does

- Treats a new skill as a reusable execution block.
- Converts repeated workflows into concise SKILL.md instructions.
- Stores deterministic helpers in `scripts/`, knowledge in `references/`, and templates in `assets/`.
- Refines skill descriptions and guidance using user feedback and observed behavior.
- Drives a closed learning loop by turning task outcomes and feedback into reusable capabilities.

## How to use it

1. Identify the core workflow and the exact trigger conditions.
2. Decide whether the workflow belongs in a new skill or as an improvement to an existing skill; prefer refining an existing skill over creating a duplicate.
3. Create or update `skills/<name>/SKILL.md` with:
   - a clear description of when to use it
   - step-by-step execution guidance
   - expected output format
   - at least one concrete example
4. Add helpers if needed:
   - `scripts/` for deterministic code
   - `references/` for domain knowledge
   - `assets/` for reusable templates or sample outputs
5. Validate that the new skill is not redundant with existing skills.
6. Use `read_file` on existing workspace skills and the builtin `skill-creator` guidance before writing.
7. If `require_review` is enabled, leave a clear review note and avoid broad runtime edits until confirmed.

## Iteration and review

- After creating a new skill, compare the next similar task to the skill's workflow.
- If the skill is incomplete or unclear, update the SKILL.md body with more direct steps.
- If `require_review` is enabled, add an explicit review note and avoid broad runtime edits until the user or maintainer confirms the change.

## Execution block mindset

A well-designed skill is a reusable execution block. It should be easier to apply than to recreate. Keep the skill focused on the workflow, use helpers for determinism, and refine it from actual task outcomes.
