# Draining a shared pipe is not one producer's inverse

Unread shared output is not private state of the producer that failed. Draining a pipe by its remembered length can remove another producer's completed bytes and leave the abandoned bytes behind, even when the remaining length is correct.

## What happened

On 2026-10-10 [23b75dd7f](https://github.com/eunomia-bpf/ebpfos/commit/23b75dd7f93001e388a7b72373367d1f8abd3043) published the GCC/G++ 13.3.0 native control using Linux `b809cfaaf37b` #63 and QEMU 8.2.2.

The [native prototype](../../experiments/proto/archive/runtime/rollback-shared-pipe-drain/README.md)
ran 96 KVM cases on 2026-10-10. Its
[analysis](../../experiments/proto/archive/runtime/rollback-shared-pipe-drain/analysis.md) and
adjacent [CSV](../../experiments/proto/archive/runtime/rollback-shared-pipe-drain/measurements.csv)
cite retained compressed raw under
`results/px1-rollback-shared-pipe-drain-20261010a/`.

Two producers in different processes wrote distinct byte patterns to one
ordinary pipe in both orders, with no reader consumption before rollback.
Restoring all four failed-producer fields succeeded in all 96 cases. Draining
everything lost the other producer's output in all 32 cases. Limiting the
drain to the failed producer's byte count worked in all 16 failed-producer-first
cases, but all 16 reversed-order results had correct length and wrong bytes.
Those count-limited failures lost 32 other-producer bytes and leaked 32
abandoned bytes. All 32 pre-write failure controls preserved the other output.

## Root cause

An ordinary pipe is a FIFO byte stream shared by its producers. Remembering
a write's length does not identify where that producer's bytes sit in the
stream. The [native implementation](../../kernel/fs/pipe.c) also merges small
writes into a previous mergeable buffer. All 64 measured two-write cases
occupied one buffer before rollback; buffers did not separate producers.

In CSV case 60 the queue held `klmnoABCDEFG`. A drain of the failed write's
seven-byte count removed `klmnoAB`, leaving `CDEFG`. The remaining five-byte
length matched the other producer's successful five-byte write, while its
actual `klmno` payload was gone. No short successful write caused the error.

## Options and trade-offs

A full drain releases all queued output and destroys unrelated effects.
A count-limited drain preserves the tested other output only when the failed
write occupies the prefix; adding another producer changes that condition.
Preserving unrelated output requires a recovery contract that accounts for
shared state and source ordering, rather than a remembered local length.
Failing before any write supplies a clean control, but delaying ordinary
writes can change Linux-visible behavior and is not a generic compiler fix.
The fixture proposes no general transaction or selective-removal mechanism.

Tracking shared ordering and externally committed ownership costs source-specific recovery analysis; a private generation or byte count is insufficient. Introducing producer tags or changing ordinary pipes to another transport could simplify selective removal but would change Linux's stream semantics and its readers. Native drains add the measured I/O cost and supply no stock-verifier or compiled-runtime result. Under [Design P4/P5](../../docs/design.md), any future effect-ledger recovery must preserve unrelated completed effects without claiming that a local inverse is a transaction. The deterministic parked-reader fixture establishes this limit, not an implementation of that protocol.

## Decision and rule location

[Design P4/P5 and Safety](../../docs/design.md) own source behavior and failed-switch
recovery. An inverse acting on shared state must preserve completed effects
of other producers. Correct local restoration and successful byte counts
do not establish that property. This prototype adds no product rollback
rule, verifier gate or kernel change.

Native rollback measured 0.39–2.53 us with a drain and 30–50 ns in the pre-write
control, excluding snapshots and process handoffs. These are small fixture
observations, not replacement bounds. Native code/state remained resident;
actual switching, BTF migration and compiled eBPF were not tested. The run
retains a watchdog read timeout and two exact serial-row reassemblies.

## Notice it early

Add a second producer before assuming unread output can be reverted. Run
both write orders, record discarded bytes as well as received bytes, and
compare contents against an actually executed pre-effect control. Include
equal-length payloads: matching remaining length can hide the wrong owner.
Inspect actual native buffer sharing rather than treating one successful
write as one persistent buffer.

## Related lessons

[Already consumed output survives local rollback](px1-rollback-consumed-pipe.md),
[cancellation retains earlier pipe effects](px1-work-cancel-pipe-history.md),
[dependent inverse ordering](px1-notifier-dependent-inverses.md),
[final counters versus observed history](px1-rollback-final-count-versus-call-history.md),
[serial data interleaving](interleaved-serial-records.md).
