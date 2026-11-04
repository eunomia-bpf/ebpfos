# Cached FUSE backing descriptors exceeded inherited file limits

An optimized FUSE baseline can retain a descriptor for each cached inode and exhaust its inherited open-file budget. Raising the soft limit alone also fails if the guest hard limit is smaller than the requested value.

## What happened

The August 2 [mdtest attempt 2](https://github.com/eunomia-bpf/ebpfos/blob/3f7fe086/docs/tmp/2026-08-02-rq2-mdtest-reconsideration-preflight-attempt-2.md) passed 24 cells outside FUSE, then its live official libfuse passthrough daemon failed create with close(14) failed. A same-binary host diagnostic passed eight files at soft limit 1,024, failed 4,096 near file 1,007, and passed 4,096 at 262,144. [Attempt 3](https://github.com/eunomia-bpf/ebpfos/blob/df8fc43c/docs/tmp/2026-08-02-rq2-mdtest-reconsideration-preflight-attempt-3.md) again passed 24 non-FUSE cells but rejected guest hard limit 4,096 before daemon logging/mount, so no FUSE workload ran. The report relates these values to Linux initial rlimit constants and the exact child branch; it does not contain a live daemon limit for the child that never launched. Raw: results/experiments/mdtest-cold-metadata-rq2-preflight/20260802T084214Z-mdtest-reconsideration-preflight02/ and 20260802T090648Z-mdtest-reconsideration-preflight03/.

## Root cause

Long-lived cache entries retained backing descriptors. The first repair assumed the guest inherited the host hard limit; Linux guest startup instead supplied the smaller initial hard limit.

## Options and trade-offs

Size and establish both soft and hard limits in the actual guest process, then read back the live limit, at modest setup effort and real memory/descriptor cost. Shortening cache lifetimes releases descriptors but weakens the chosen baseline and changes its performance. Reducing namespace size changes the workload. None of these choices relaxes BPF verifier budgets or establishes Linux source equivalence; a resource-invalid baseline cannot support a speed ratio.

## Decision and rule location

The three-attempt historical protocol closed without a valid five-condition comparison; its old attempt cap is not a current authorization rule. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) own honest failure scope. A future matched experiment would need adequate actual guest limits.

## Notice it early

Scale the official baseline to the intended namespace before timing. Inspect per-process descriptor retention plus both limit values inside the guest, and capture early child errors before waiting for a mount.

## Verified functions and removable call observers, October 16

[EV's recovered coverage analysis and CSVs](../../experiments/eval/coverage/recovered-analysis.md)
find the same inherited guest hard limit while holding two compiled copies
of 254 functions and their observers. Raising only the soft limit reaches
4,096; 60 observer attachments then return EMFILE and 32 workload children
cannot open output files (exit126). The setup failure receives no successful
workload or coverage credit. Actual guest startup limits are soft1,024 /
hard4,096. Setting both to65,536 permits the complete counting run without
changing any program, verifier rule or verifier budget. A replay of the
previously failed archived controller/payload separately varies its inherited
file limit. Raw: `results/ev-eval-20261016-09/`. This is descriptor capacity
on cold preparation, not per-call instrumentation cost or a larger verifier.

The [RT locked-growth comparison](../../experiments/rt-live/grown-locked-views-20261020/analysis.md) exposed another inherited resource difference: native readers received an 8 MiB memory-lock soft limit, while compiled readers inherited an unbounded limit. The initial pair failed a fixture assumption before any compiled growth checks. Readers now lower only their own soft limit to 64 KiB, leave hard limits unchanged, and record inherited limits; oversized growth then returns EAGAIN in both arms without changing mappings, values or lock accounting. The failure remains in compressed evidence.

The [32-caller CRC agent pair](../../experiments/eval/git-crc-agent32-20261023/analysis.md) retains EMFILE while reading a contract during preparation. The replacement controller reads its inherited descriptor limits, raises only the soft limit from 1,024 to 4,096, and keeps the hard limit 4,096 and verifier limits unchanged. Completed control execution predates this driver repair; failed setup and repair costs are charged to agent mode. Partial setup boundary checks receive separate observed counts. The resumed reader follows the original control work directory; its first path failure and original exit1 remain in compressed evidence.

The [October22 RT batch-control measurement](../../experiments/rt-live/resident-batch-control-cost-20261022/analysis.md) ([CSV](../../experiments/rt-live/resident-batch-control-cost-20261022/results.csv)) first times out, then diagnostic replay records manager-load EMFILE on fresh offer 27 with all four old bindings preserved. Every resident version had retained an unused cold manager journal in addition to its target program. The framework now releases noncurrent, inactive journals through the compiled manager before more preparation; active journals and all version programs stay owned. Two full 32-block runs each load 144 targets, acknowledge 136 cold-journal releases and peak at 530 open descriptors under the same soft limit 1,088 (hard 4,096). Resident requests show 93.76%/92.70% median paired control-latency savings; this includes loading/publication transport, not ordinary calls. Preserve the incomplete initial run and the explicitly terminated diagnostic separately from completed prices. The [later cold-candidate retirement](../../experiments/rt-live/retire-refused-batch-process-20261022/analysis.md) removes the next retained resource: unused targets from refused offers. Check the whole retirement batch against active and undo selections before closing handles; keep closed candidate numbers invalid after descriptor reuse. Retiring 28 unused targets releases 91 loader descriptors, while published graphs remain held by L1 even after unlink and loader closure. An empty active set is not evidence that suspended calls have returned; the failed published-ID expectation remains recorded. The [global lifetime readback](../../experiments/rt-live/global-lifetime-readback-batch-process-20261022/analysis.md) now reports loader residency separately from actual program-ID lookup. Across 255 status snapshots, selective waits skip unrelated held published graphs, and whole-set timeout leaves their ownership intact; neither readback is a quiescence proof. The [global acceptance/CSV](../../experiments/rt-live/accepted-global-batch-process-20261022/analysis.md) separates undo history from selected code ownership: global commit now discards history without unlinking, then explicit retirement releases four loader program handles that the baseline kept open. All four published IDs remain leased by L1; discarding undo rights supplies no quiescence proof. Invalid diagnostic options preserve history, and stale candidates stay invalid after retirement. The [accepted rollback/readmission test](../../experiments/rt-live/accepted-rollback-readmission-process-20261022/analysis.md) executes a third batch and restores the exact accepted second version, then loads a fourth after all previous loader handles retire. Actual fourth-load descriptors reuse 10/20 from version1, yet old selectors still refuse; eight published IDs remain held while all eight loader handles close. Background queries keep both process views active throughout these control operations.

The [October27 V 512-task startup/CSVs](../../experiments/v-linking/repeated-scale-20261027/analysis.md) fails its report-pipe assertion after 337 successful worker pidfd checks, before any queued transition. Each worker retains two pipe descriptors and one pidfd. The failed controller does not print errno; child pipe EOF diagnostics print stale Success, so EMFILE is not claimed as an observed errno. A fresh retry reads guest soft/hard open-file limits 1,024/4,096, sets both to8,192 in the userspace launch, reads them back and passes all512 tasks. The separate-native control from the failed pair already passed and is reused without another native boot. This raises the caller’s resource limit without changing verifier budgets or Linux version bodies; failed startup keeps zero transition coverage.
