# A guest memory panic did not increment the host OOM counter

A healthy host counter cannot establish that every stock-verifier guest has enough memory. Incomplete guest output remains a missing measurement even when QEMU exits successfully.

## What happened

On 2026-10-10, WK completed all 21,322 preparations for `wk-20261010T001808Z`: 14,077 original/auxiliary bodies compiled and 14,004 load candidates. Exact-object lookup reused 10,208 raw verdicts; 3,796 loads needed KVM. Guest 15 used four vCPUs, 4 GiB RAM and four concurrent loaders. Its serial recorded `xargs: '/one' terminated by signal 9`, followed by `Kernel panic - not syncing: System is deadlocked on memory`. QEMU returned 0, but the stream lacked both the result end marker and completion marker.

Commit `859b66b0b2ce08a1907e07d96e499acdcc2314ce` records this preparation checkpoint and the guest failure. The original/auxiliary counts are not an own-body or closure-complete admission denominator; [WK status](../../experiments/wk-whole-kernel/STATUS.md) reports those separately.

The host cgroup's `oom_kill` counter remained 11 before and after this failure. [Original compressed serial](../../results/wk-20261010T001808Z/kvm/15.serial.gz) and [observed guest/host facts](../../results/wk-20261010T001808Z/guest-memory-observation.json.gz) retain the evidence. This was a stock admission batch; source entries were never executed. The complete full-run admission delta and single-pass timing were still pending when this observation was recorded.

## Root cause

The guest explicitly reported a memory deadlock; that failure belongs to the guest's memory domain, while the inspected counter belongs to the host. The incomplete stream does not establish which allocation or individual source function caused it. QEMU's zero return code also does not establish completed measurement.

## Options and trade-offs

The existing batch collector retains incomplete serials and retries only loads lacking complete raw records, using individual-load guests on its second attempt. Completed groups remain reusable. Individual retries reduce loader overlap but cost more guest boots; their outcome still needs measurement. Increasing every guest's RAM would consume more shared host memory without identifying this failure's allocation. Stock verifier semantics and proof budgets remain unchanged.

Reducing loader concurrency preserves source semantics and stock checks but can lengthen a batch. Treating a zero QEMU exit or unchanged host counter as success is cheap but would invent admission for missing records. The design requires complete measurements rather than that shortcut. [Batch collector](../../tools/eval/whole_image/run.py), [design](../../docs/design.md).

## Decision and rule location

[Design Measurement](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own honest admission evidence. Inspect guest serial and completion independently of host counters; keep interrupted loads unmeasured until complete records exist.

## Notice it early

Keep guest panic text, loader return, complete result markers and host counters as separate observations. Before retrying, identify exactly which objects lack raw verdicts and retain complete groups. The missing end markers in `859b66b0` catch this failure even though QEMU returned zero; no individual allocation cause is established.

## Related lessons

[Host group OOM](../../docs/dev/lessons/workspace-group-oom.md), [guest output attribution](interleaved-serial-records.md), [deferred BPF destruction](deferred-bpf-object-destruction.md), [offline cache validity](offline-cache-validity.md).

## Complete source contracts exhausted a controller guest, October26

The [RT scheduler group check and CSVs](../archive/experiments/rt-linking/scheduler-group-20261026/analysis.md)
records a 2-GiB guest explicitly OOM-killing its native-link controller after
eight baseline records. The complete diagnostic archive reports controller
exit 137 and about 1.7 GiB anonymous RSS; no journal was prepared and no
replacement execution follows from this attempt. It is not a compiler or
verifier rejection. Raw: `results/rt-scheduler-group-20261026-01/`.

The controller copied complete contract trees during registry serialization
and deserialization. Streaming the full JSON, moving parsed values, releasing
the prior local cache before reloading the locked authoritative file, and
avoiding writes of unchanged state retain all source facts and checks.
An 8-GiB retry still exhausts memory after preparing all 32 methods and
selecting 29 across four classes: retaining all expanded contract trees is
itself too large. Complete contracts now remain JSON text in memory and in
registry format 2; reload validates one expanded contract at a time and
comparison decodes the required resident. Format 1 remains readable. Fourteen
retirement controls and eight persistence/concurrency/corruption controls
retain their decisions, including logical snapshot equality, malformed
encoded data and legacy import. The later retries retain 8 GiB. The adjacent
analysis distinguishes the complete OOM
archive, an interrupted harness attempt, and a subsequent overlap-errno
expectation failure. A complete guest archive can still contain a failed
controller; inspect both the kernel log and operation receipts.

## Recurrence during the C6 whole-image run, 2026-10-11

The [guest 95 observation and CSV](../history/wk-runs/wk-20261011T115921Z-guest-memory-95.md)
retain the same failure on the frozen C6 image: actual KVM, four vCPUs,
4 GiB RAM, a loader killed by signal 9, and the guest memory-deadlock panic.
QEMU again returns zero without result-end or completion markers; no batch
archive exists. Raw `results/wk-20261011T115921Z/kvm/95.serial.gz` remains
alongside the compressed host readback. This recurrence includes no host
OOM-counter comparison and establishes no allocation or individual-function
cause. The existing collector retries only missing measurements in individual
guests with the same RAM, CPUs, compiled objects and verifier limits; recovery
and the whole saved-log audit remain pending at the observation. A generic
boot/transport warning must be read together with the actual guest panic,
without turning missing records into compiler or verifier rejections.

Guest 97 of `wk-20261011T175901Z` recurs with the same loader signal 9 and
explicit memory-deadlock panic after readiness and result-begin, but no
result-end, completion or archive despite QEMU returning zero. The
[paired failure readback and CSV](../history/wk-runs/wk-20261011T175901Z-transport-readback.md)
preserve its actual four-vCPU/4-GiB invocation and all 128 expected candidates.
The other observed failure, guest 88, has no readiness or panic and ends with
controller termination after boot-ROM text; these failure classes must remain
separate. No host counter comparison or allocation/function cause is established.
Missing-load recovery and full admission/closure remain pending at this bounded
observation; no RAM, verifier budget or compiled body is changed.

The [October15 WK guest32 recurrence/CSV](../history/wk-runs/wk-20261014T114931Z-guest32-memory-20261015.md) records two signal9 loader deaths and the same Linux memory-deadlock panic in the existing four-CPU/4-GiB full run. QEMU returns0; results begin but never end or complete. The controller survives and its existing individual missing-load retry remains responsible for recovery. No host cgroup counter was read, no allocation/function cause is inferred and no missing verdict becomes a rejection. Raw serial and readback remain under results/wk-20261014T114931Z/.
