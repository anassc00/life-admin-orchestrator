---
name: update-changelog
description: >
  Changelog manager for life-admin-orchestrator. Use when the user mentions new commits
  are ready, asks to update the changelog, prepare a release, or asks what version to
  bump to. Consolidates commits in English and proposes a SemVer bump in releases/changelog.md.
---

# update-changelog

Maintains `releases/changelog.md`. Canonical version: `[project] version` in `pyproject.toml`.

## Process

1. **Read or init** `releases/changelog.md`. If missing, create it with the standard
   header (`# Changelog`, SemVer note, `---`). Extract the latest version entry
   (fallback: `pyproject.toml`, else `0.1.0`).
2. **Read commits** since the last release entry (fallback: last 20):
   ```bash
   git log --oneline -20
   ```
   Group by Conventional Commits type; detect `feat!`/`BREAKING CHANGE`. If a commit has
   no type prefix, infer it from the message.
3. **Consolidate in English** as past-tense entries under: Breaking Changes / New
   Features / Bug Fixes / Performance / Internal. Omit entries with no user-facing
   impact unless asked.
4. **Propose the bump** (strict SemVer):
   - **MAJOR** — endpoint/field removed or renamed, optional→required, incompatible type change, auth mechanism replaced.
   - **MINOR** — new endpoint, new optional field, deprecation, new config option.
   - **PATCH** — bug fixes, security patches, internal refactors, docs/tests only.
   If ambiguous, ask the user. Show current → proposed version with a one-line reason
   and **wait for confirmation**.
5. **Write** — prepend `## [X.Y.Z] - YYYY-MM-DD` after the header with only non-empty
   sections; update `pyproject.toml` version. Never overwrite an existing version entry;
   never create git tags.
