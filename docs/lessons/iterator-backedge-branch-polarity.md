# Iterator exhaustion used the wrong branch direction

A loop lowering must know which successor continues the loop before combining its source condition with an iterator's exhaustion test. Treating the true successor as the backedge in every conditional branch can turn exhaustion into another iteration. This is a control-flow preservation problem, separate from proving an iterator's bounds or transporting live loop state. [September 25 repair](https://github.com/eunomia-bpf/ebpfos/commit/d5784444e519f45c09f0938703d88620428373e9).

## What happened

On 2026-09-25, [d5784444](https://github.com/eunomia-bpf/ebpfos/commit/d5784444e519f45c09f0938703d88620428373e9) repaired the C++ countdown lowering. It had always replaced the source branch condition with `condition AND has_next`. For a branch whose false successor was the header, a false `has_next` therefore selected the header. The patch uses `condition AND has_next` for a true-edge backedge and `condition OR exhausted` for a false-edge backedge. The [whole committed fixture](https://github.com/eunomia-bpf/ebpfos/blob/d5784444e519f45c09f0938703d88620428373e9/tests/llvm-guarded-pointer-integer/test_numeric_iterator_lowering.py) adds the latter form: an i64 countdown initialized from a positive i32 count, a volatile store, and `remaining == 1` selecting exit on true and header on false. It requires one lowering and the new OR expression. Its existing companion continues on `remaining > 1` and requires the AND expression.

The fixture compiles a host driver against LLVM 18, runs the pass, verifies the resulting LLVM module and checks its printed form. Those are retained test assertions, not a recorded passing invocation or a differential execution. Neither the repair nor this review supplies a named KVM run, an observed excess store count, or stock admission for this new case. The [historical lowering](https://github.com/eunomia-bpf/ebpfos/blob/d5784444e519f45c09f0938703d88620428373e9/tools/component-gen/ebpfos_pointer_provenance_pass.cpp) also retains source stores and adds iterator cleanup blocks; the polarity correction alone proves neither the complete iteration contract nor all exit-value handling.

## Root cause

The lowering already had `backedge_successor_index` but did not use it when constructing the combined condition. The wrong Boolean expression is directly visible in the [patch](https://github.com/eunomia-bpf/ebpfos/commit/d5784444e519f45c09f0938703d88620428373e9). Inference from the branch truth table: on an exhausted iterator the old false-edge form continues regardless of the original condition, potentially repeating source effects. The retained evidence does not establish how many such effects occurred in a real kernel.

## Options and trade-offs

Declining false-edge loops is a small, faithful restriction but leaves those loops' stock proof-work problems unresolved. Selecting AND or OR from the actual successor preserves the intended exit direction with little compiler effort and no verifier changes. Canonicalizing every loop to a true-edge backedge is another available approach, but it requires maintaining successor order, PHIs and branch metadata through a wider CFG change. Neither approach makes an arbitrary iteration cap faithful: the iterator extent and all early exits still need their own source argument. Setup and cleanup add code and work; these fixtures supply no timing comparison. Generic C++ LLVM lowering with source-equivalent effects fits [Design P2–P4 and Execution](../design.md); the historical Python generator and successor executor are retired.

## Decision and rule location

The historical repair selected the Boolean expression by the recorded backedge successor. Today's semantic obligation lives in [Design Compilation, Verification and Execution](../design.md), with unchanged stock verifier rules in [AGENTS.md](../../AGENTS.md#safety-invariant). This repairs a source-visible expression defect in the old pass; complete loop admission and kernel continuation remain open. The separate [exit-PHI lesson](checkpoint-exit-phi.md) and [scalar-range lesson](loop-scalar-range.md) retain later failures that this patch did not solve.

## Notice it early

Pair equivalent loops with opposite branch directions and inspect all four combinations of source condition and exhaustion. Verify that exhausted states select exit in both forms, then compare actual iteration counts, ordered stores, early exits and cleanup against the native source. LLVM module verification catches malformed SSA but cannot establish those behavioral observations. [Retained paired fixtures](https://github.com/eunomia-bpf/ebpfos/blob/d5784444e519f45c09f0938703d88620428373e9/tests/llvm-guarded-pointer-integer/test_numeric_iterator_lowering.py), [execution-evidence rule](../../AGENTS.md#execution-evidence).
