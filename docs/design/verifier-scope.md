# Verifier guarantee scope

The operator approved all six options below on 2026-10-25, with no inserted checks. Each function records which of them it relies on. The headline reports every tier separately, and the fully proven count stays as defined.

- **A. Reads through kernel-typed pointers.** These use the stock fault-handled BTF pointer loads, which add nothing on the normal path; a faulting read yields zero. A read is no longer proven to hit a live object.
- **B. The source's own invariants.** A pointer that the Linux source dereferences without a check is non-NULL and trusted in the version too, through stock argument annotations inferred from the source. Memory safety then holds under those invariants.
- **C. Indirect calls whose target set does not close.** These keep the original indirect call, typed by the field prototype at load time; targets are neither enumerated nor verified. The compiler/JIT behavior is in [compilation.md](compilation.md).
- **D. Per-CPU and execution context.** These follow the source's own discipline. Accesses stay typed through the per-CPU KOperations, but the current CPU and the preemption state are not proven.
- **E. Loops bounded by a kernel protocol** (lock retry, sequence-counter retry, list walk). These are accepted without a termination proof by one generic, upstreamable verifier rule; such a loop terminates whenever the native one does.
- **F. Write authority.** This widens from the fields the function's own source writes to the fields of the types it writes.

## Budgets and rules

- **Budgets** are raised where whole-image results need it: stack size, the instruction and state limits ("the sequence of jumps is too complex"), and call depth. Every raise is recorded with the whole-image gain it produced.
- **Field-range facts.** A struct field's value range, inferred from every writer and proven at every write site, is carried as a BTF tag. The verifier reads it when the field is loaded, so loops bounded by a field verify by ordinary bounded-loop analysis, with nothing added at run time.
- **Open-coded iterators** call a kfunc on every iteration. They are used only where measured necessary.

## Implemented rules and remaining work

The generic processed-instruction/program-size limit is 8,000,000 and the
pending jump-state limit is 16,384. The [83-root comparison](../../experiments/u-verifier/budgets-20261028/analysis.md)
records four causal body gains, five new complete loads, zero observed losses
and one diagnostic-limited root. Stack/backend and field-range writer proofs
remain pending; no call-depth failure class was observed.

Option E's `loop:kernel_protocol` contract uses stock SCC state coverage while
retaining memory and resource checks. Its [66-root comparison](../../experiments/u-verifier/protocol-rule-20261028/analysis.md)
records 130 KVM loads, 50 causal body gains and 48 complete-load gains among
60 comparable pairs, with all exceptions retained. Native progress remains
an assumption. Default compiler integration and joint post-A–D tiers remain
pending; load success does not claim execution of those bodies.
