# Object operation rebinding transfers code ownership as well as dispatch

The recorded failure or scope limit shows why object operation rebinding transfers code ownership as well as dispatch.

## What happened

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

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

## Root cause

Replacing the operations table transferred the code reference without acquiring its owning module reference.

## Options and trade-offs

Rebinding just the pointer is cheap but can retire live code or deplete reference counts. Acquiring matching operations references preserves Linux lifetime with bookkeeping effort. End-state compiled object bindings need complete type/version and effect lifetime proofs; native two-view measurements do not establish stock component admission or product cost.

## Decision and rule location

The existing rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Close inherited files and unload after rebinding; check module/reference accounting and creator-owned dispatch.

## Related lessons

[allocation reference protocols](allocation-reference-protocols.md), [live object ownership](live-object-ownership.md).
