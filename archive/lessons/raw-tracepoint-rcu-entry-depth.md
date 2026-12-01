# A raw-tracepoint wrapper adds its own RCU scope

The native caller's context is only part of a compiled entry's context. An entry wrapper can add protection and nesting before the program runs, so an oracle that expects identical counters at both points can reject correct execution. [Prototype](../../experiments/proto/archive/native-abi/interrupt-rcu-pointers/analysis.md).

## What happened

On 2026-10-10 commit `61cfccd1` records a four-vCPU KVM control using Clang 18.1.3/BPF v3, native GCC 13.3.0 and Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.

The native caller's RCU nesting count was not the compiled callee's entry
count in the
[interrupt pointer prototype](../../experiments/proto/archive/native-abi/interrupt-rcu-pointers/analysis.md).
The first runtime oracle assumed equality. All 12,288 compiled calls arrived,
but every one of the 24 context/level/program cells reported a depth error:
the compiled entry count was exactly one greater than the native count.
This failing oracle is retained in
`results/px3-interrupt-rcu-pointers-20261010-02/`.

The corrected oracle separately records value, storage and depth errors.
All 12,288 calls pass in
`results/px3-interrupt-rcu-pointers-20261010-03/`, with zero recursion misses
and no native IRQ, preemption or RCU-state changes. The same admitted
programs run in both contexts through the actual stock entry wrapper.

## Root cause

`__bpf_trace_run` wraps the program in `rcu_read_lock_dont_migrate` and
`rcu_read_unlock_migrate`, in addition to its recursion guard. Native task
levels 1/2/3 therefore become compiled levels 2/3/4, and hard-interrupt levels
0/1/2 become compiled levels 1/2/3. A compiled local RCU scope adds another
level and restores its entry level; the wrapper restores the native caller's
level before returning.

## Options and trade-offs

Assuming caller/entry equality is simple but ignores real stock-wrapper work.
Recording both points and checking balanced restoration costs diagnostic
instrumentation while preserving the actual Linux entry semantics. Removing
the wrapper to simplify the comparison would change the tested context.
This fits design P4/P7; stock verification is unchanged, and nesting counts
establish neither entry performance nor arbitrary pointer lifetime. [Design](../../docs/design.md), [control](../../experiments/proto/archive/native-abi/interrupt-rcu-pointers/analysis.md).

## Decision and rule location

The [native control](../../experiments/proto/archive/native-abi/interrupt-rcu-pointers/control.cpp)
models the wrapper's extra level; the [design](../../docs/design.md) owns typed entry
contexts and [AGENTS.md](../../AGENTS.md#execution-evidence) owns measured
claims. No product compiler or verifier rule resulted.

## Notice it early

Describe and measure the whole entry path when assigning a context contract.
A counter sampled immediately before a wrapper call is not necessarily the
counter visible inside compiled code. This adds no verifier rule and does
not establish the contracts of other entry mechanisms or NMI.

## Related lessons

[Saved RCU qualifiers](rcu-pointer-qualifier-after-unlock.md), [inherited protection](inherited-protection-and-local-unlock.md), [execution contexts](../../docs/dev/lessons/execution-context.md), [protocol observation phase](protocol-oracle-phase-state.md).
