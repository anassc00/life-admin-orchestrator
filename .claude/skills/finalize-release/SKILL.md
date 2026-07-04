---
name: finalize-release
description: >
  Release finalizer for life-admin-orchestrator. Use when the user asks to finalize a
  release, cut a version, consolidate the changelog, or works on a release/* branch.
  Snapshots releases/changelog.md into releases/vX.Y.Z.md and bumps the version.
---

# finalize-release

Consolidates the working changelog into an official versioned release.

## Process

1. **Read** `releases/changelog.md` and the current version from `pyproject.toml`
   (`[project] version`). If the changelog has no pending entries, stop and say so.
2. **Detect the bump** from the pending sections (priority MAJOR > MINOR > PATCH):
   `Breaking Changes` → MAJOR; `New Features` → MINOR; only fixes/internal → PATCH.
3. **Confirm the plan** with the user before writing anything:
   current version, detected bump, new version, files to create/modify
   (`releases/vX.Y.Z.md`, `pyproject.toml`, reset `releases/changelog.md`).
   Accept a manual version override.
4. **Create the snapshot** `releases/vX.Y.Z.md`:
   header `# Release vX.Y.Z` + date + bump type, then the changelog content minus the
   `# Changelog` header and any internal `Suggested Version` annotations.
   Never overwrite an existing snapshot — warn and stop.
5. **Bump** `pyproject.toml` version and reset `releases/changelog.md` to its header block.
6. **Report** and suggest (do not run): commit `chore: release vX.Y.Z`, tag `vX.Y.Z`,
   merge the release branch. All release content in English.
