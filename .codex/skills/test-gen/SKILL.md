---
name: test-gen
description: Create a failing isolated unit test for a new entity, use case, or business rule before implementation.
---

Read `.codex/context.md`. Put tests under `tests/unit/{domain,application,infrastructure}`
according to the layer. Domain/application tests use fakes and never import Django or
infrastructure. Follow Arrange/Act/Assert, `self.sut`, `test_should_*`, at least one happy
path, and at least one typed-domain-error case. Report the path and the command to run it
in RED state.
