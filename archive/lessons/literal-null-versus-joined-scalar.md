# Literal null was confused with pointer and joined scalar facts

A literal zero used as a memory base is different from an unknown scalar, an arena address and a stack pointer. Repairing a scalar-base rejection by inserting an address-space cast must preserve those distinctions through arithmetic and joins; preserving a zero address also does not establish native fault behavior. [September 25 repair](https://github.com/eunomia-bpf/ebpfos/commit/6858d31497d36a4659de5448469571c1bdd1f2bd).

## What happened

On September 25 at 16:13 UTC, [6858d314](https://github.com/eunomia-bpf/ebpfos/commit/6858d31497d36a4659de5448469571c1bdd1f2bd) reported rejection at instruction 2864: R1 was scalar zero before a 64-bit load. Its explanation points to `ma_pivots` returning NULL for `maple_dense` and `mtree_range_walk` retaining `pivots[0]`. The inspected [pinned maple-tree source](https://github.com/eunomia-bpf/ebpfos-linux/blob/a15b1437c8165a78111130bb81fc8d2a9bb64e29/lib/maple_tree.c) contains both operations. That source inspection does not establish that a valid native caller reaches the dense-node branch or intentionally faults; the commit's stronger interpretation remains attributed, without a native control here.

The repair introduced ZERO rather than reusing WORD, so `scalar + 0` and `frame pointer + 0` need not become cast candidates. It reports 378 unit casts including (2864, R1), 1,484 aggregate casts including (7345, R1), and 43 passing test files, including 21 cast tests. Those are the author's reported scan/test results. The full [fixture patch](https://github.com/eunomia-bpf/ebpfos/commit/6858d31497d36a4659de5448469571c1bdd1f2bd) checks candidate sites and inserted instruction bytes; it names no raw results directory or fresh KVM admission/fault run. Cast counts are neither verifier work nor a performance measurement.

The inspected [cast predicate](https://github.com/eunomia-bpf/ebpfos-linux/blob/a15b1437c8165a78111130bb81fc8d2a9bb64e29/include/linux/filter.h) selects `insn_is_cast_user` only for immediate 65536, whereas the fixture emits immediate 1. The complete [pinned fixup case](https://github.com/eunomia-bpf/ebpfos-linux/blob/a15b1437c8165a78111130bb81fc8d2a9bb64e29/kernel/bpf/fixups.c) converts immediate 1 to a 32-bit move clearing upper bits before JIT. Zero therefore remains zero, but the comment's user-cast cmovz explanation names a different conversion; neither explanation proves identical native fault behavior. The [x86 emitter](https://github.com/eunomia-bpf/ebpfos-linux/blob/a15b1437c8165a78111130bb81fc8d2a9bb64e29/arch/x86/net/bpf_jit_comp.c) and separate [fault-semantics lesson](fault-semantics.md) keep address construction distinct from recovery status and effects. This source check corrects the attribution, without a new execution result.

## Root cause

The old class model had no distinct literal-null fact. Reusing the class for loaded address words would propagate address meaning into ordinary scalar arithmetic, while an arena cast changes the representation of a nonzero 64-bit value. The repair's frame-pointer example explains the resulting truncation hazard. [Full repair and controls](https://github.com/eunomia-bpf/ebpfos/commit/6858d31497d36a4659de5448469571c1bdd1f2bd).

A remaining precision gap is inferred from the complete repaired analysis and [era-end source](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/tools/component-gen/target_upstream_jit_request.py): a nonzero immediate gets PLAIN, but `merge_class(PLAIN, ZERO)` returns ZERO. A join of zero with seven therefore cannot justify the documented “provably literal zero” fact. The candidate set also accumulates across visits, so changing a later fact would not alone retract a recorded cast. No branching counterexample was executed, and this review claims neither an admitted bad program nor an observed changed address. The gap is distinct from [forgotten frame conflicts](forgotten-frame-conflict-at-loop-join.md).

## Options and trade-offs

Leaving the scalar-base rejection visible preserves the unchanged verifier's verdict but does not complete compilation. A special ZERO class cheaply avoids promoting every addition of zero; its join must still distinguish unreachable input, unknown scalar and definitely zero. A conservative join can lose cast opportunities and require stronger source facts, at additional compiler-analysis effort, while preventing unjustified changes of 64-bit addresses. Reusing WORD or casting all scalar bases is simpler but loses Linux representation fidelity. The historical Python bytecode packer is retired; today's C++ compiler must establish typed memory facts before stock admission. [Repair](https://github.com/eunomia-bpf/ebpfos/commit/6858d31497d36a4659de5448469571c1bdd1f2bd), [Design Compilation and Verification](../../docs/design.md).

Checking emitted casts is a fast diagnostic. A matched native/eBPF KVM control must additionally compare error or fault status, recovery and partial effects, with the actual source caller's contract. That costs guest execution and gives bounded evidence, but is necessary for Linux fidelity; removing the access or modifying verifier semantics would not settle it. No performance benefit follows from fewer casts without real source timing. [Fault semantics](fault-semantics.md), [Design Measurement](../../docs/design.md).

## Decision and rule location

September 25 adopted ZERO and the byte-level fixtures; the PLAIN/ZERO join remains at era end and is historically **open**, as is the attributed fault-equivalence claim. The packer route is retired. Current obligations live in [Design Compilation and Verification, Memory and Measurement](../../docs/design.md) and [AGENTS.md Safety invariant and Execution evidence](../../AGENTS.md): typed memory, original observable behavior and honest stock/KVM evidence, with no new verifier exception from this lesson.

## Notice it early

Inspect the fact at every incoming edge before inserting a representation-changing cast. Include zero/nonzero joins, both worklist orders, scalar-plus-zero and frame-plus-zero controls; proposed controls are not executed evidence. Compare the actual source caller's valid node classes, then test native and compiled fault outcomes separately from cast placement. The [original fixture](https://github.com/eunomia-bpf/ebpfos/blob/6858d31497d36a4659de5448469571c1bdd1f2bd/tests/target-upstream-jit-request/test_arena_address_space_cast.py) covers direct literal zero and arithmetic, not the zero/nonzero join or native fault outcome.

## A joined NULL argument became a trap, October 19

The [RQ2 counterexample and CSV](../../experiments/eval/overhead/task-null-contract/analysis.md)
executes `settimeofday(NULL, NULL)` in separate native/compiled KVM guests:
native returns zero; compiled faults at its inserted UD2. Both optional source
arguments reach the native call through joins. Recognizing only a direct NULL
constant allowed the guard pass to hide the boundary's missing nullable
contract by trapping a legal source operation.

The compiler now preserves explicit NULL arms through reachable PHIs and
selects for the ordinary contract checker. The matching image refuses the
wrapper, while all 21 other emitted ELFs remain byte identical in the matched
22-source comparison. Three explicit select/cyclic-PHI controls and the existing
47 ordinary/scope/iterator/undefined/unobserved cases pass; repetition adds no
guards. Four corrected KVM pilot arms complete 20 workload windows, retaining
the refused wrapper as a native functional control with no compiled cost.
No nullable annotation or verifier relaxation is inferred from source shape.
The actual optional-callee closure and containing WK acceptance remain open.

## A user address was guarded as kernel memory, October 19

The [query-wrapper comparison](../../experiments/eval/overhead/scale-queries/analysis.md)
finds another legal-NULL failure: native `getresuid(NULL,NULL,NULL)` returns
`EFAULT`, while compiled execution hits an inserted invalid-instruction trap.
The actual native user-write helper already has an `arg:address` parameter.
It observes address bits, including zero, and performs its own user-access
fault handling. The compiler's mandatory-pointer classifier forgot that role.

The generic NULL pass now honors the image's existing address-word contract.
Seven before/after controls preserve NULL address calls and keep guards on
actual loads and kernel-pointer calls, including uses following an address
call. Matched four-source KVM admissions remain four/four; the baseline
objects match the failed pilot byte for byte. Four repaired pilot boots pass
20 windows with separate native runs, legal NULL errors, valid output bytes
and ordinary workloads. No annotation, registration or verifier rule changes.
Containing WK acceptance remains pending. The NULL-join refusal above still
applies to a true pointer boundary lacking a nullable contract.
