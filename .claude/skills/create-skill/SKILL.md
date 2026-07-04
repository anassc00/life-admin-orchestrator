---
name: create-skill
description: >
  Skill factory. Use when the user wants to create a new Claude Code skill, automate a
  repetitive workflow, or add a custom slash command. Designs hybrid skills that trigger
  by description (automatic) or by command (manual).
---

# create-skill

Guide the user through defining a new skill, then generate it in the modern format.

## Definition interview

Ask one question at a time and wait for each answer:

1. **Name** — kebab-case ID (e.g., `test-runner`). It becomes the `/name` command.
2. **Automatic trigger** — in which situations should Claude activate it on its own?
   (e.g., "when modifying migration files", or "never" for manual-only).
3. **Steps** — the exact process the skill must follow, in order.

## Generation

Create `.claude/skills/<name>/SKILL.md`:

- **Frontmatter**: `name` + `description`, both in English. The description must be rich
  in trigger keywords ("Use when the user…") — it drives automatic activation.
- **Body**: a clear Input → Process → Validation flow. Target **under 80 lines**.
- Reference `docs/architecture.md` for any repo structure or convention — never
  duplicate those rules inside the skill.

## Validation

- No paths or commands in the skill that don't exist in the repo (verify with `ls`/grep).
- No overlap with existing skills in `.claude/skills/` — if the new skill needs another
  one's logic, invoke it by reference (e.g., "run `/check-arch`").
- Remind the user: each new skill is a maintenance surface — prefer extending an
  existing one when in doubt.
