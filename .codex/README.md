# Codex project workflows

`AGENTS.md` is the always-on project context. Read `.codex/context.md` for the full
architecture and use the workflow files in `.codex/skills/` for repeatable operations.

The role prompts in `.codex/agents/` are focused review contracts. They are intentionally
read-only unless a workflow explicitly asks Codex to implement a fix.

Suggested commands in a Codex chat:

- `$feature-plan` — turn an idea into an implementation plan and ADR.
- `$new-feature` — implement a feature with a red/green/refactor loop.
- `$fix-backend` — diagnose and fix a backend failure.
- `$check-arch` — check placement, naming, and imports.
- `$code-review` — review the pending diff against project invariants.
- `$strict-code-reviewer` — perform an adversarial review focused on real production faults.
- `$test-gen` — write a failing unit test before implementation.
- `$update-docs` — synchronize README, API, and architecture docs.
- `$commit-pro` — stage, propose a Conventional Commit, and wait for confirmation.

If the current Codex client does not discover project-local `$` skills automatically,
open the corresponding `.codex/skills/<name>/SKILL.md` and use it as the task contract.

These are chat instructions, not shell executables. The Markdown files in
`.codex/agents/` define review roles; they do not register or launch agents automatically.
Codex can read them directly, or delegate a focused check when delegation is requested.

Run shell commands from the repository root. Install backend tooling with
`uv sync --extra dev`; install frontend dependencies with `cd frontend && pnpm install`.
For a read-only format check, use `uv run ruff format --check .`; `ruff format .`
rewrites files. Ordinary reviews must not run `scripts/dev.sh --migrate` or
`scripts/start.sh`, which apply database migrations.
