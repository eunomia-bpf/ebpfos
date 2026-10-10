# An acquired guard did not establish verifier preemption state

A verifier-tracked reference can enforce release of a guard without tracking the CPU context that guard represents. Correct reference balance therefore does not by itself prove that sleeping, yielding or IRQ/preemption transitions are valid.

## What happened

The [complete 2026-10-06 effect notes](../history/2026-10-06-effect-idiom-transitional-notes.md#archived-lockingmd), [0c18bf2c](https://github.com/eunomia-bpf/ebpfos/commit/0c18bf2c) and [5fde6046](https://github.com/eunomia-bpf/ebpfos/commit/5fde6046), distinguish acquired private guards from the verifier's `active_preempt_locks`. The scoped plain-spin wrapper called original lock/unlock primitives, including their preemption changes. Its reference tracking did not set that verifier state; the proposed subset therefore required non-sleepable programs and exclusion of unknown sleeping calls and yields. Adding stock preemption operations around the full native primitive would double the native count. IRQ and RCU needed their actual stock state protocols, not generic reference tokens.

The two real pilots, `ptrace_may_access` and `d_instantiate`, compiled but rejected with `R1 must be referenced or trusted`: FENTRY argument types did not establish lifetime. A separate trusted-current-task guard diagnostic admitted its balanced case and rejected missing/double release, forged guard and use after release; an invalid projection failed emission. Real composition bound none and executed zero compiled calls. Raw: `results/u-spin-pilots-2d3e-20261006.tar.gz`. That diagnostic neither proved the real pilots nor authorized substituting the current task for a source argument.

## Root cause

Reference obligations, trusted object lifetime and execution-context state are different verifier facts. A guard name or BTF layout cannot create the latter two. Native primitives already perform context transitions that an additional wrapper can duplicate.

## Options and trade-offs

An acquired token makes omitted releases visible but needs the actual context protocol and source synchronization as well. Restricting a historical pilot to non-sleepable contexts was safe but limited coverage. Using stock context operations requires faithfully decomposing source transitions, ordering and error paths; it costs compiler analysis and must avoid extra preemption changes. Blanket trust or relaxed sleep checks would weaken safety. Current design removes these native wrappers: compile the original lock/context closure, use stock state tracking where valid, and retain unsupported cases honestly. The zero-admission pilot established no performance improvement.

## Decision and rule location

[Design Verification and Safety](../design.md), [locking idiom](../idioms/locking.md) and [AGENTS.md](../../AGENTS.md) own source synchronization and unchanged stock semantics. The historical guard API is retired; reference accounting remains insufficient evidence of context validity.

## Notice it early

List native and verifier transitions separately. Check sleepability, preemption/IRQ ordering and every exit, including failures. Inspect actual entry trust and run negative controls for both release balance and illegal context operations.
