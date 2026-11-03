# Code-directory moves after final measurements

No code directory is moved by this reorganization. The current `tools/` and
`runtime/` paths remain the build and import interfaces while compiler,
linker, measurement and KVM jobs are active. The [module map](../../docs/code-map.md)
is the navigation entry point. Final measurement results and the owners of
live build commands must be available before deciding whether any move below
is useful; these are proposals, not queued execution.

| Current location | Proposed location | Reason and dependencies to settle |
|---|---|---|
| `tools/componentizer/fixtures/` | `tests/compiler/fixtures/componentizer/` | Put compiler fixture inputs beside the existing compiler fixtures. First inspect every C++ include, shell build recipe, lit input and source snapshot path; keep a fixture next to its pass when relative includes make that clearer. |
| `tools/componentizer/tests/` | `tests/compiler/componentizer/` | Put integration controls beside the existing compiler cases. First establish which checks are integration tests and which intentionally build beside a pass; update lit and pytest discovery without duplicating tests. |
| `runtime/structops-eval/` | `runtime/tests/structops/` | Group the existing struct-ops controls with runtime test fixtures if they remain test-only after final results. Establish whether any production/export build still consumes them before moving them. |

Keep `tools/compiler.py`, `tools/rt.py`, `tools/aot/`,
`tools/componentizer/`, `tools/eval/`, `tools/kvm_guest/`,
`runtime/link/`, `runtime/native/` and `runtime/measure/` at their current
paths. Their interfaces already have distinct jobs; a directory rename alone
does not remove duplicate implementations or improve the final experiment.
Shared loader/compiler functions remain in their existing owning modules.

For a later accepted move, use `git mv` in the same main checkout, update
imports, build recipes, fixture links and the module map together, and verify
the affected existing build/KVM checks through their owning lanes. Paths
embedded in a currently running command or frozen input are a reason to
retain that directory until its owner finishes. No symlink wrapper, parallel
implementation or new dispatcher is proposed.
