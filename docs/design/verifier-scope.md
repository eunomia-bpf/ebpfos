# Verifier guarantee scope

The operator approved all six options below on 2026-10-25, with no inserted checks. Each function records which of them it relies on. The headline reports every tier separately, and the fully proven count stays as defined.

- **A. Reads through kernel-typed pointers.** These use the stock fault-handled BTF pointer loads, which add nothing on the normal path; a faulting read yields zero. A read is no longer proven to hit a live object.
- **B. The source's own invariants.** A pointer that the Linux source dereferences without a check is non-NULL and trusted in the version too, through stock argument annotations inferred from the source. Memory safety then holds under those invariants.
- **C. Indirect calls whose target set does not close.** These go to native code through the open boundary, typed by the field's prototype. The targets are not enumerated.
- **D. Per-CPU and execution context.** These follow the source's own discipline. Accesses stay typed through the per-CPU KOperations, but the current CPU and the preemption state are not proven.
- **E. Loops bounded by a kernel protocol** (lock retry, sequence-counter retry, list walk). These are accepted without a termination proof by one generic, upstreamable verifier rule; such a loop terminates whenever the native one does.
- **F. Write authority.** This widens from the fields the function's own source writes to the fields of the types it writes.

## Budgets and rules (supplement, 2026-10-27)

- **Budgets** are raised where whole-image results need it: stack size, the instruction and state limits ("the sequence of jumps is too complex"), and call depth. Every raise is recorded with the whole-image gain it produced.
- **Field-range facts.** A struct field's value range, inferred from every writer and proven at every write site, is carried as a BTF tag. The verifier reads it when the field is loaded, so loops bounded by a field verify by ordinary bounded-loop analysis, with nothing added at run time.
- **Open-coded iterators** call a kfunc on every iteration. They are used only where measured necessary.

**Option C, refined (2026-10-27).** An indirect call whose target set is not closed is compiled as the original indirect call: `callx`, with the argument types checked against the field prototype at load time and nothing checked at run time. The targets are not verified. See [compilation.md](compilation.md).
