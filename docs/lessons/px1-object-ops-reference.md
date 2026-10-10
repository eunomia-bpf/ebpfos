# Object operation rebinding transfers code ownership as well as dispatch

Two native queue implementations completed 40,002 operations with zero
wrong-layout accesses and 9.02 ms overlap. Objects kept their creator's
operations after task creation-view changes and descriptor inheritance.
Evidence: `results/px1-pipe-views-20261010c/console.log.gz`.

The first run used `replace_fops` without `fops_get`: closing files depleted
the module reference count, warned in `module_put`, and unloading produced an
Oops (`results/px1-pipe-views-20261010b/`). Acquiring replacement references
fixed removal. `no_llseek` is absent on this test kernel; creation uses
`nonseekable_open`. End-state object bindings live in `docs/design.md`
Per-process kernels; this is a native diagnostic, not a coexistence route.
