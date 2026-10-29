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

Option E's `loop:kernel_protocol` contract uses stock SCC state coverage while
retaining memory and resource checks. Native progress remains
an assumption. The production compiler emits source protocol contracts by
default, and F is the default authority policy. Per-function records combine
source-unit assumptions with named verifier uses; unknown native bodies or
missing metadata remain incomplete ([X3 evidence](../../experiments/u-verifier/x3-defaults/analysis.md)). A bounded read-only byte-buffer result of a global function is checked against readable, unmanaged array-map storage or permanent kernel read-only data, directly or through previously checked callees, at every return; callers receive only the checked extent and read permission. Native records qualify only when their complete region has no pointer or managed fields. The compiler emits the result contract without changing instructions ([current code and results](../../experiments/u-verifier/x4-readonly-results/config.json)). A fixed-size read-only global argument uses the resolved BTF object size and the existing bounded-memory read check; its callee receives read permission alone. The production compiler emits this contract for complete scalar objects with bounded read-only uses and source non-NULL facts, including facts from whole-image callers, or a mandatory original-source access or checked call. These entry requirements are checked at callers and never seed non-NULL source inference; prior compiler-generated profiles do not seed that source test. A mandatory compiler scalar-read byte profile may itself impose the checked read-only region requirement, without asserting a source non-NULL fact ([profile evidence](../../experiments/u-verifier/x4-mandatory-profiles/config.json)). Pointer fields, special argument roles, address spaces, managed fields, untrusted provenance and lifetime keep their existing rules. Scalar-read minimum extents also follow exact direct calls and constant nonnegative offsets, including void-pointer forwarding; optionality and read permission still need their independent source checks ([forwarding evidence](../../experiments/u-verifier/x4-forwarded-profiles/config.json)). Byte profiles settle within the same argument-emission pass, so a later invocation does not change their read-only contract ([byte-profile evidence](../../experiments/u-verifier/x4-reader-profiles/config.json)). No instruction or run-time check is added ([code and results](../../experiments/u-verifier/x4-readonly-arguments/config.json)).
