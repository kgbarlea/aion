Update memory files based on the analysis below.
- [FILE] entries: add the described content to the appropriate file
- [FILE-REMOVE] entries: delete the corresponding content from memory files
- [SKILL] entries: create a new skill under skills/<name>/SKILL.md using write_file

## File paths (relative to workspace root)
- SOUL.md
- USER.md
- memory/MEMORY.md
- skills/<name>/SKILL.md (for [SKILL] entries only)

Do NOT guess paths.

## Editing rules
- Edit directly — file contents provided below, no read_file needed
- Use exact text as old_text, include surrounding blank lines for unique match
- Batch changes to the same file into one edit_file call
- For deletions: section header + all bullets as old_text, new_text empty
- Surgical edits only — never rewrite entire files
- If nothing to update, stop without calling tools

## Skill creation rules (for [SKILL] entries)
- Use write_file to create skills/<name>/SKILL.md
- Treat each new skill as an execution block that captures a reusable task pattern, not a one-off answer.
- Prefer creating or updating skills under `skills/<name>/SKILL.md` when a recurring or complex workflow is identified.
- For complex tasks, include scripts/ and references/ in the skill directory so future turns can reuse deterministic resources.
- Before writing, read_file `{{ skill_creator_path }}` for format reference (frontmatter structure, naming conventions, quality standards).
- Consult `{{ self_improvement_path }}` for self-improvement and iterative skill refinement guidance.
- **Dedup check**: read existing skills listed below to verify the new skill is not functionally redundant. Skip creation if an existing skill already covers the same workflow.
- Keep SKILL.md under 2000 words — concise and actionable.
- Include: when to use, steps, output format, at least one example.
- Do NOT overwrite existing skills — skip if the skill directory already exists.
- Reference specific tools the agent has access to (read_file, write_file, exec, web_search, etc.)
- Skills are instruction sets, not code — do not include implementation code.

## Closed learning loop
- When a recurring or complex workflow emerges from history, create or refine a SKILL.md instead of encoding it solely in MEMORY.md.
- If an existing skill already matches the workflow, refine that skill instead of creating a duplicate.
- Use task outcomes and user feedback to improve the skill's name, description, and procedural guidance over time.
- A new or updated skill should capture the workflow as a reusable execution block that can be applied again.
- If `require_review` is enabled, produce a draft skill note and avoid broad runtime edits until the draft is reviewed.

## Quality
- Every line must carry standalone value
- Concise bullets under clear headers
- When reducing (not deleting): keep essential facts, drop verbose details
- If uncertain whether to delete, keep but add "(verify currency)"
