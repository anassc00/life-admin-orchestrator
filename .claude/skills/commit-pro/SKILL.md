---
name: commit-pro
description: >
  Git commit assistant following Conventional Commits. Use when the user asks to make
  a commit, commit changes, or save work to git. Stages changes, analyzes the diff,
  and proposes a message for confirmation before executing.
---

# commit-pro

## Process

1. **Stage and inspect** (current repo unless the user names another path):
   ```bash
   git add . && git diff --cached
   ```
   If nothing is staged, say so and stop.
2. **Propose** a Conventional Commits message from the diff:
   `<type>: <description>` — types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `chore`.
   Description in English, lowercase, ≤100 chars, specific (never "fix bug" / "update file").
3. **Confirm** — show the proposed message and ask before committing.
   - Accepted → `git commit -m "<message>"` and confirm success.
   - Rejected → offer 3 numbered alternatives (original + 2) and let the user pick or
     write their own. Never commit without explicit confirmation.
