# Effect results and their completed prefix

The cold effect ledger now publishes each operation's result and its completed
prefix together before cancellation resumes. Separate native and compiled KVM
boots pass **32 protected cancellations**, preserving exact `AuvBC`. In32
deliberately split-publication controls, both write results exist but the prefix
still contains only the first; an explicitly unsafe replay then produces
`AuvBCC`. Recording individual results does not make a separate progress counter
consistent with them.
[Cases](../../archive/experiments/pp-process-versions/effect-prefix-data/cases.csv), [outcomes](../../archive/experiments/pp-process-versions/effect-prefix-data/outcomes.csv).

[The shared header](../rt-live/function_view_effect.h) adds a caller-owned
array/capacity/completed ledger and `rt_function_view_effect_append`. One cold
disabled-cancellation interval covers the operation, its signed-word result and
errno, and advancing completed. A negative return is a completed attempt too;
the helper neither retries, sums nor interprets effects. Invalid storage/count
refuses with EINVAL; full capacity refuses with ENOSPC before invoking the
operation or changing any slot/prefix. KVM controls retain−1/EIO followed by
2^40/0, advance the prefix to two even for the failed attempt, and preserve both
entries through a full-capacity refusal.
[Controls](../../archive/experiments/pp-process-versions/effect-prefix-data/controls.csv).

This is an explicit caller contract: initialize the ledger before publishing
the interruptible inverse; serialize access; retain entries, arguments, code and
object leases through recovery. The operation cannot mutate the ledger or its
slots, change cancellation mode, throw or longjmp, and must return normally.
It may block and delay cancellation. Reset/reuse requires all readers/recovery
to finish. The prefix is not a durable transaction, automatic rollback proof,
process-death recovery or permission to replay an unrecorded effect.

Both guests run two process groups with opposite file-owned split/remap policy
versions, two selection phases, both descriptor flag states and incoming deferred
or asynchronous cancellation. Each apply creates a provisional file and two
aliases, migrates the existing owned16-byte progress record to24 bytes, writes
`A`, and waits for a fork descendant to consume it, append `uv` and acknowledge.
The first appended operation writes `B`, records1/0 and advances completed to1.

The protected second append writes `C` and blocks inside the operation before
return. The control instead records `C` with the preceding single-result helper,
then blocks before incrementing completed. The controller confirms the actual
read syscall/fd and cancels in those windows. Protected calls need gate release;
the split controls cancel without it. Cleanup reacquires the owner and verifies
the complete inverse/argument/old-selector journal. Both slots contain1/0 after
join; completed is2 protected versus1 control. Diagnostic write counts never
enter the inverse or replay decision.

The source inverse sums only the committed prefix, projecting accepted3 versus2
and delivered1. It resumes across actual EINVAL alias cleanup, ERANGE generated
reverse-migration refusal and RLIMIT_NOFILE-induced EBADF selector restoration.
After repair, three inverse calls suffice; an idle recovery invokes none.
Existing and fresh objects retain coherent method bindings, selector flags and
descriptor counts restore, and the child reads exact output through EOF.
The deliberate control retries `C` from the incomplete prefix, adding one
duplicate byte. Its final logical3/3 progress does not erase that extra byte.
Protected histories total160 bytes; controls192, including32 duplicate bytes.
This is a constructed bad composition/replay control, not required legacy API
behavior. The migrated records are owned work records, not Linux VMA/file layouts.
[Objects](../../archive/experiments/pp-process-versions/effect-prefix-data/objects.csv), [methods](../../archive/experiments/pp-process-versions/effect-prefix-data/methods.csv),
[explicit checked obligations and limits](../../archive/experiments/pp-process-versions/effect-prefix-data/compatibility.csv).

The [reader](effect_prefix_report.py) compares new native/compiled cases and
methods. Existing strict readers get a temporary view excluding only
`factory-prefix-*`, independently checked from untouched raw. All38 retained
regression tables pass with their original subset scopes; actual full logs have
**1,440 split/1,408 remap checks per guest**, with no unexpected failures.
Owner88/selected40/update-result8/effect-result16 remain unchanged; the new
separate ledger is24 bytes on the executed LP64 ABI. Six host C/C++ syntax checks
pass and four BPF policy sections are byte-identical to the preceding effect
handoff run. **Zero new timing samples**; ordinary component calls unchanged,
total per-call binding cost unisolated.
[Scope](../../archive/experiments/pp-process-versions/effect-prefix-data/retained-scope.csv), [layout](../../archive/experiments/pp-process-versions/effect-prefix-data/owner-layout.csv),
[clients](../../archive/experiments/pp-process-versions/effect-prefix-data/client-compatibility.csv), [policy bytes](../../archive/experiments/pp-process-versions/effect-prefix-data/policy-code.csv).

The compiled guest links and restores the historical272-original/230-scheduler
PP cohort with2,062 matching entry-byte checks, zero controller errors and
complete BusyBox body equality to separately booted native Linux. All816 original
object/authority/final-IR inputs match the retained bundle. Both boots use its
actual Linux7.1.8 #6 image,4 vCPUs/2GiB and TSC readback; LLVM18.1.3 BPF and
GCC13.3.0 native bootstrap stimulus. Existing L1 extensions and inherited
2,048-subprogram/1,000,000 processed-instruction limits remain. No kernel,
verifier, JIT, budget or KOperation change.
[Runtime](../../archive/experiments/pp-process-versions/effect-prefix-data/shared-runtime.csv), [images](../../archive/experiments/pp-process-versions/effect-prefix-data/images.csv),
[all boots](../../archive/experiments/pp-process-versions/effect-prefix-data/guest-attempts.csv), [inputs](../../archive/experiments/pp-process-versions/effect-prefix-data/retained-artifacts.csv).

**Whole image linked in place remains2,336 together** at this publication.
An independent bounded two-offer preparation emits `bpf_get_current_pid_tgid`;
its separate native/normal/forced switch is in progress. This PP replay adds no
unique function coverage and runs no whole-image compiler/admission batch.
PoC5 advances through multi-operation progress publication. Native bootstrap,
supplied alias membership/inverse/lifetime obligations remain explicit; automatic
compatibility inference, two stateful scheduler algorithms, workers/IRQ,
arbitrary sleeping compiled frames and agent-evolution acceptance remain open.

Raw:`results/rt-pp-effect-prefix-20261017-01/validated/{native,compiled}/`.
[Archives](../../archive/experiments/pp-process-versions/effect-prefix-data/archives.csv) retain exact frozen sources,
executables, generated migration, recipes and compact observations; both ZIPs
pass full CRC and the835-member historical PP bundle remains a dependency.
Owned completed scratch/raw retire after analysis/extract publication; two RT
build roots remain below3GiB each.

After `4d02167a0` was pushed, [retirement](../../archive/experiments/pp-process-versions/effect-prefix-data/retirement.csv) removed 3,705 completed files/417,202,176 allocated bytes across two owned build/raw paths. The inventory was persisted before deletion and each completion retained. Raw directory citations above are historical. All 7,011 canonical cohort/repair object-authority-final-IR references, both manifests, runtime quarantine, both image pairs, the shared PP input bundle and preceding PP/shared-memory archives remain hash-identical. Compact observations reproduce 43 effect-prefix and retained regression CSVs byte-for-byte, preserving earlier subset scopes. Both exact new archives pass CRC and SHA256. [Readback](../../archive/experiments/pp-process-versions/effect-prefix-data/retirement-checks.csv). No live reader or foreign path was removed; two reusable RT roots remain below3GiB.
