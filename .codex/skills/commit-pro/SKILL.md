---
name: commit-pro
description: Prepare a safe Conventional Commit for reviewed life-admin-orchestrator changes and require confirmation before committing.
---

Inspect `git status`, the complete unstaged and staged diff, and run `$code-review` when
the change is non-trivial. Stage only the intended project changes. Propose one English,
lowercase Conventional Commits message under 100 characters. Show the staged summary and
wait for explicit confirmation. Never commit without confirmation and never create tags.
