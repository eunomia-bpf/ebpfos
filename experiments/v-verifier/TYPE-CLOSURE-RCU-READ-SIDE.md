# RCU read-side compiler attempt, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**This is not a completed closure pilot.** Original-source selection succeeds,
but compilation stops before BPF code generation, stock admission or KVM
execution. Zero functions are newly admitted and zero paired cases run.
The full-window pointer-offset fix is separately completed in
[its report](TYPE-CLOSURE-DYNPTR-ACCESS.md).

The smallest selected enter/read/exit group is `bpf_rcu_read_lock`,
`get_task_cred`, `bpf_rcu_read_unlock` in canonical Linux
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`. The LLVM graph has three bodies,
one defined CPU-local storage object (`__preempt_count`) and twelve assembly
sites. Matching frozen BTF supplies the 2,368-byte task and 136-byte cred
layouts. These small IR counts do not establish a small complete callee
closure, and no fixture-created credential is claimed as an owner export.

The compiler diagnostics now print every unsupported source instruction and
its containing function before stopping. The first attempt left eight of twelve sites:
four GS-relative preemption-count updates, two assembly scheduler calls,
one LOCK compare/exchange statement with `.smp_locks` metadata and one `ud2`
trap. Four empty compiler barriers lowered. All unsupported statements retain
their original operands, constraints and source information. No unsupported
body is emitted as BPF.

Native original-IR code generation independently confirms two live
`R_X86_64_PLT32 preempt_schedule_thunk` relocations. The thunk is absent from
the selected IR's C-level direct-call graph. The pinned assembly body saves
registers and calls `preempt_schedule`; the unlock path therefore has a real
scheduler dependency. Native code generation here is a diagnostic: its
object is neither linked to a replacement service nor executed as an oracle.
Discarding this call based only on a private fixture's expected counter
would not compile the source's complete callee closure.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/v-rcu-read-side-closure-20261007`, [results/v-rcu-read-side-closure-20261007.tar.gz (record)](../../archive/history/data/v-rcu-read-side-closure-20261007.tar.gz.md), `results/v-rcu-section-closure-20261007/`, `results/v-rcu-section-pipeline-tests-20261007/`.

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-rcu-read-side).
