# Execution tickets must distinguish different caller records

The allocator runtime had a real quiescence defect: two execution slots could
both issue ticket `1`. Delivering each caller's ticket to the other slot cleared
both records, and a complete drain reported zero while **two actual source calls
still retained pointers**. Separate native and compiled KVM guests reproduce
that false zero. Product runtime C now allocates execution tickets from the
inventory writer's sequence. The repaired pair rejects all sixteen wrong-slot
completions, preserves both held records and completes 168 inputs/336 original
Linux calls through layout publication, rollback and old code removal.

## Counterexample and repair

The selected source component remains admitted Linux `pcpu_block_update`, with
two entries per loaded object, four supplied CPU-local records and generated
32-to-40-byte migration. The preceding [claim test](racing-claims-analysis.md)
contended for one record and one entry slot. Here two actual old source entries
run on different CPUs and pause after their first original calls. Each has an
executing slot. The cold caller deliberately delivers their saved completion
tickets to the opposite slots.

`results/rt-slot-tokens-unsafe-20261013-02/` compiles the three retained old
runtime files from the pushed claim pair: `execution.c`, `arrival.c` and
`execution_writer.h`. Both guests return tickets `1/1`; both crossed completion
requests succeed. Their slot code versions and holders become zero although
neither source syscall has returned. Closing admission and scanning the complete
supplied inventory then returns zero with no blockers and two live source calls.
The diagnostic does not migrate, publish or retire this falsely drained graph.
It releases both holds and joins both source calls before intentional control
exit 12. Workload cleanup exits 143; this is a counterexample, not a completed
workload. The archived old runtime is compiled eBPF, not a native fallback.

The cause is the local counter in `reserve_execution`. Its ticket distinguished
successive uses of one slot, but not two slots in the same inventory. Atomic
writer exclusion did not fix this namespace collision. The corrected helper
takes the writer's even generation and assigns `generation + 1` to the reserved
slot. Every completed writer interval releases the next even generation; two
reservations therefore cannot issue the same ticket within a stable inventory.
Unbound execution, bound execution and bound input claims all use that helper.
A bound input's claimant and execution ticket now name the same writer interval.

An occupied slot still refuses. Existing overflow refusal remains; a slot whose
stored ticket is not older than the current writer ticket refuses as stale.
Failed crossed completions advance the writer generation but change no slot.
Public function signatures, record layouts and BTF layout versions stay fixed.
Only compiled runtime code changes; no verifier, kernel, native-set entry or
KOperation changes, and no ordinary source-call lookup is introduced.

Tickets remain scoped to an inventory with stable membership and lifetime.
They are not capabilities across inventories. A live inventory cannot reset or
exchange slots. Old reservations made with local counters must finish before
deploying this protocol; this test does not rewrite in-flight old tickets. Both
manager variants in the replacement regression use the repaired protocol.
General Linux context, alias and producer discovery remains open.

## Repaired execution and manager replacement

Successful pair: `results/rt-slot-tokens-20261013-01/`. Both controller and BusyBox
workload exits are zero. Eight pairs of actual held source calls receive distinct
positive tickets. All sixteen crossed completions return `-ESTALE`; complete
slot bytes remain unchanged and neither source syscall returns prematurely.
The existing joint-drain test finishes callers individually and still refuses
migration, publication and retirement until the second actual call finishes.

The producer and single-input claim races also run: accepted inputs survive
copy cancellation, checked inverse refusal, partial journal rollback, full
four-record layout publication and old descriptor closure. One claim wins in
each queued-input race, retains one pending reservation and completes once.

| Observation per repaired guest | Count |
|---|---:|
| Held source pairs / wrong-slot completion refusals | 8 / 16 |
| Concurrent claim pairs / winners / busy refusals | 8 / 8 / 8 |
| Producer pairs / initially deferred offers | 8 / 16 |
| Accepted / completed inputs / original Linux calls | 168 / 168 / 336 |
| Source loads / closes / rejected second entries | 26 / 26 / 8 |
| Publications / remaining-source refusals | 9 / 24 |
| Complete holder / input / object observations | 32 / 784 / 58 |
| Copy cancellations / inverse refusals / partial journal reversals | 8 / 4 / 8 |
| Residual registration targets / unexpected failures | 0 / 0 |

Eighteen complete native/compiled streams match byte-for-byte. Inputs and
completed operations use only the preceding projection of the two producers'
opaque acceptance tickets. The new execution tickets, full holder records and
claimant values are not projected. Extraction checks each bound input's claimant
equals its actual reserved execution ticket. Both unprojected input histories,
crossed requests and complete before/after slot bytes are committed.

Fresh regression: `results/rt-slot-runtime-regression-20261013-01/`. Both new
guests match all eighteen complete streams for actual manager replacement:
nine manager loads/closes, eight replacements, four held manager calls, four
saved successful continuations, 160 entries/320 original calls and zero errors.
It uses the repaired ticket allocator in the independent handover too.

Ten component data/count streams per guest match the preceding claim pair,
`results/rt-racing-claims-20261013-02/`. Eleven regression data/count/transaction
streams per guest match `results/rt-percpu-runtime-20261013-03/`, including the
full joint handover observations. These are **42 baseline comparisons**.
Opaque execution ticket values deliberately change, so complete old ticket
histories are not claimed equal. Each new guest's full histories are checked
against its separate native oracle and retained in raw output.

## Image change, admission and first build failure

`results/rt-slot-tokens-unsafe-20261013-01/` fails before any guest because the
old RT build tree and its static libbpf archive were removed by shared cleanup.
No compiler or verifier rejection is claimed. The runner now accepts explicit
`--kernel-build` and `--libbpf` paths and records their identities. It reuses
the retained L1 image and static library in place, with no image or BTF copy.
The removed build tree is not reconstructed.

Both counterexample and repaired/regression pairs use Linux 7.1.8 **#6 SMP
PREEMPT**, Clang/LLD 18.1.3, four CPUs and 1 GiB. Image:
`.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage`, SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
libbpf: `.build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a`, SHA256
`d467b35c147eb1c9471d8f9c15d355ef8ec11c95842a6e865e97ac8bb3ae9952`.
This differs from the preceding #2 image; cross-run timing changes are not
attributed to the runtime repair. The actual old/new ticket counterexample
and repair run on the same #6 image. No whole-image batch runs in this workstream.

The repaired manager processes **10,454 instructions**. The replacement manager
variants process **11,452/11,453**, and the independent handover **1,404**, under
unchanged 1,000,000 work limits. Actual named source-global checks and rejected
second loads remain in raw logs. The 156 admission records cover the two newly
executed successful pairs. Original provider and source component objects are
byte-identical to pushed evidence; manager code changes for the ticket fix.
No original-function admission gain is claimed.

Primary workload traces record 11,848/9,081 native/compiled Linux allocator
calls, including 6,824/5,489 BusyBox calls, with no recorded `LOST`. Those kernel
workload calls are separate from the private compiled component's 336 calls.
Original caller closure, cross-loaded direct-call publication, complete Linux
holder discovery and live BusyBox binding remain open. Live replacement share
remains zero; the 80% BusyBox-path target is not achieved by this test.

## Timing and evidence

| Phase | Native median | Compiled median | Samples |
|---|---:|---:|---:|
| Source layout publication | 11.150 us | 3.895 us | 8 |
| Source closed interval through publication | 2.733200 ms | 1.0854555 ms | 8 |
| Accepted ordinary source entry | 255.0475 us | 271.592 us | 128 |
| Regression manager publication | 1.3755 us | 6.330 us | 8 |

Separately booted guests share a host. Ordinary measurements include command
transport, CPU pinning, input/reservation checks, map reads and CSV writes;
they are not bare Linux-call costs or zero-overhead evidence. The original
direct source objects contain no new switching work. All samples are retained.

`slot-tokens-*.csv` includes the false-zero counterexample, actual crossed
requests, full slot and input bytes, state and migration/journal observations,
program identities, admission, timings, traces, baseline comparisons and the
failed build. Every CSV is below 1 MB. Compressed raw includes old source
snapshots for reproducible counterexample replay. Failed expanded work is
archived only after this analysis and extracts are pushed. README commands
select the retained image and library explicitly.
