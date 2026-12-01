# Whole-image cleanup lacked publication of its analysis and CSV

Raw output can disappear when a test's exit trap removes its temporary console or a whole-image retention operation deletes its payloads before data publication. Printing a log or retaining an uncommitted summary does not establish that its evidence will survive. Today's requirement is a pushed analysis and adjacent small CSV before raw deletion. The September case below is an inspected cleanup risk, not a witnessed lost run; the October case records an actual retention-path repair. [Historical runner](https://github.com/eunomia-bpf/ebpfos/blob/a33e42c6b7ef6ee12c9dd89b0c9a058b9ac98117/tests/source-state-component/run-kvm.sh), [current rule](../../CONTRIBUTING.md).

## What happened

The [October 21 loop comparison](../experiments/p-asm-files/loop-guard-canonicalization-20261021/analysis.md) resumed a partial verifier run with reused batch names, overwriting aggregate traces for eight saved checkpoints. Available archives were preserved, future attempts received distinct names, and all eight loads were rerun. The final audit requires complete measurement/verifier/libbpf triplets for every fresh verdict. Checkpoint JSON alone cannot recover a lost trace; the adjacent CSV credits the replacement KVM receipts and records the loss.

An earlier instance is in the 2026-09-25 [a33e42c6 runner addition](https://github.com/eunomia-bpf/ebpfos/commit/a33e42c6b7ef6ee12c9dd89b0c9a058b9ac98117), 02:23 UTC. Its whole 47-line shell script creates a temporary directory and installs an EXIT/HUP/INT/TERM trap that deletes it recursively. QEMU's combined output goes only to that directory's `console.log`. After the 90-second four-vCPU KVM attempt, the runner prints the log, checks the PASS marker and decoded debug-exit status, and exits; cleanup therefore applies to a failed marker/status check as well as success. It has no retained results-directory argument or analysis/data publication step. An external caller could save stdout, but neither the addition nor [02d81ac0's deletion](https://github.com/eunomia-bpf/ebpfos/commit/02d81ac0cdeecb6c81af2bd818b9f393b9af0651), eight minutes later, identifies such a capture or any executed run. Inference: invoking this script without external retention would remove its only on-disk console before independent review. No actual historical data loss or failed guest is claimed.

The September demonstration was withdrawn as non-production; its generated methods and limited source claim are covered separately by [source admission scope](source-less-admissions.md). That withdrawal does not establish execution or repair the general evidence-retention property. The analysis/CSV publication requirement used to assess today's handling lives in current [CONTRIBUTING.md](../../CONTRIBUTING.md); it is not presented as an already implemented September publisher.

On 2026-10-10 [ca4f41fe](https://github.com/eunomia-bpf/ebpfos/commit/ca4f41fe), inspection of WK's active runner found `finish_run` publishing
only `STATUS.md` before `retention.prune` removed generated objects/units and
aged out full raw runs. Retaining a compressed per-function table did not
implement CONTRIBUTING.md's separate requirement to commit and push an analysis
and its adjacent small CSV before deleting raw output. The earlier interrupted
`033216` compaction had handled that ordering manually, recorded in
[the cache control analysis](../history/2026-10-10-wk-cache-controls.md).

The repair puts explicit-path analysis/CSV publication inside the shared
retention operation, before its first payload deletion. It covers live full
runs and external raw archives through retained compact metadata. A failed
commit or push leaves raw payloads intact. Interrupted runs get an explicitly
incomplete data record; completed single-plugin timing updates its record
after that timing is actually available.

The host regression refuses publication while three completed-run fixtures
still contain their actual fixture objects. All three raw directories and
object payloads survive; normal retention resumes only when the publisher
returns successfully. Extraction controls distinguish partial progress,
pre-report clocks and completed comparison clocks. All 84 WK host tests
passed; these include mocked orchestration and are not KVM execution.
Raw tests and the current progress snapshot are under
`results/wk-20261010T035509Z/`, cited in its
[analysis and CSV](../history/wk-runs/wk-20261010T035509Z.md).

The later [compact-archive lesson](retained-archive-layout.md#compact-archive-lost-report-metadata) records [4e77e96e](https://github.com/eunomia-bpf/ebpfos/commit/4e77e96e)'s distinct metadata-loss repair: archival dropped inputs needed to reproduce an already published report. Its 85-test host diagnostic preserves the earlier 84-test log and claims no new stock measurement. This file owns the earlier publication-before-deletion trap.

The completed [110731 delta and CSV](../history/wk-runs/wk-20261010T110731Z-delta.md)
show the expected lifetime after correct publication: two-run retention
removes the old `073245` raw directory, including its diagnostic recipe,
while retaining comparison tables in `wk-history`. A later recipe lookup
fails before creating its planned script; the follow-on console and
summarized retrieval observation remain in the new run. A fresh calculation
through committed `audit.previous_value` reads the archived tables and
independently reproduces every 20,965-name delta in 12.636566 seconds, with
zero compiler/KVM calls. Metadata retention does not promise that disposable
raw recipes remain live. No original observation or published CSV is changed.

## Root cause

The October 11 [interrupted focused regression recovery and CSV](../history/wk-runs/wk-early-regressions-20261011T002447Z.md)
records an actual recurrence outside the full-run publisher. Its unfinished
`results/wk-20261010T181917Z/early-regressions-stock/` child disappeared when
two-full-run retention retired the published parent. Dedicated diagnostic
analysis/CSV had not been pushed; original cache-preflight records were lost.
Surviving preparation contains only a 299-byte BIOS console and zero verdict
triplets, with no recovered exit status or established process-loss cause.
The later completed stock table independently admits the three intended
objects, whose exact verdict keys match; that does not make the interrupted
guest successful. Focused diagnostics now use independent results roots,
publish their own analysis/CSV, and retire generated payloads only afterwards.
Publishing a parent run does not publish unfinished child diagnostics.

The September runner gave disposable binaries/initramfs and irreplaceable attempt output one cleanup lifetime. Its unconditional trap owns the log even after a failed verdict; printing that log is only a possible external capture channel. This is a source-derived risk, unlike an identified missing raw archive. [Whole runner](https://github.com/eunomia-bpf/ebpfos/blob/a33e42c6b7ef6ee12c9dd89b0c9a058b9ac98117/tests/source-state-component/run-kvm.sh).

The successful run's status-publication path and the automatic raw-retention path did not implement the analysis/CSV ordering that the manual interrupted-trial cleanup used. Raw availability could therefore change without the required committed data record. The source repair and refused-publication host control support this diagnosis; this lesson does not claim that an unrecorded KVM run was replayed.

## Options and trade-offs

A temporary exit trap cheaply reclaims test binaries and the generated initramfs but also discards the console if they share a directory. An explicit caller capture can preserve the printed stream at small disk cost, provided failure/interruption paths actually retain it. Keeping compressed raw logs outside disposable build storage and publishing their analysis/key CSV costs orchestration and repository work, while making the original failure reviewable. This concerns test infrastructure, not Linux behavior or stock-verifier acceptance; it supplies no runtime speedup and fits today's [design Measurement](../../docs/design.md) and [shared-work/evidence rules](../../CONTRIBUTING.md). Copying canonical IR, BTF or images is unnecessary for retaining a small console. [Historical cleanup mechanism](https://github.com/eunomia-bpf/ebpfos/blob/a33e42c6b7ef6ee12c9dd89b0c9a058b9ac98117/tests/source-state-component/run-kvm.sh).

Manual publication is simple but easy to omit on automatic runs. Integrating
the existing repository publication work adds small metadata files and git
operations while preserving raw evidence on an external publication failure.
It adds no verifier policy, runtime provenance gate or execution claim.
The current rule lives in [CONTRIBUTING.md](../../CONTRIBUTING.md).

Leaving summaries uncommitted is less work but does not preserve the required reviewable result when raw expires. Refusing deletion on publication failure uses disk longer; integrating the existing publisher adds host git work and keeps evidence recoverable. These choices leave Linux semantics, stock checks and runtime performance unchanged and fit [Design P9/Measurement](../../docs/design.md). An interrupted progress extract still supplies no completed admission or timing.

## Decision and rule location

[CONTRIBUTING.md](../../CONTRIBUTING.md) owns the publication-before-deletion rule. [WK retention](../../tools/eval/whole_image/retention.py) invokes the existing analysis/CSV publisher before removing payloads. The repair adds no product admission policy.

## Notice it early

Inspect where stdout/stderr are first written and which exit trap owns that path. A proposed failing-marker control should leave the original console available independently of terminal scrollback; publication failure must retain the raw payload. These are proposed retention checks, not KVM runs performed by this history workstream. The September runner has no executed witness here. [Authored path and trap](https://github.com/eunomia-bpf/ebpfos/blob/a33e42c6b7ef6ee12c9dd89b0c9a058b9ac98117/tests/source-state-component/run-kvm.sh).

Refuse the publisher while fixture objects are still present, and verify every affected raw directory survives. Check partial, completed and timed records separately, including CSV size and explicit paths. Do not equate a STATUS commit with publication of the execution analysis and key data.

## Related lessons

[Interrupted replay](interrupted-replay-request.md), [damaged cache output](damaged-generated-cache-output.md), [compact metadata loss](retained-archive-layout.md#compact-archive-lost-report-metadata), [register traces versus key data](verifier-register-traces-versus-key-data.md), [disk pressure](../../docs/dev/lessons/disk-pressure.md).

## Retry overwrite, 2026-10-11

The [object-reader control](../archive/experiments/u-imports/typed-object-arguments-20261011.md)
preserved the candidate BPF serial and verifier archive under separate names,
but reused `native.serial.log` before publication. The earlier native raw was
overwritten; its summary survives. The report claims matching output only for
the final retained native/BPF pair, not for the missing earlier native trace.
[Availability extract](../archive/experiments/u-imports/typed-object-arguments-20261011-retention-scope.csv).
Freeze each attempt's output directory before a retry; raw retention includes
protection against overwrites, not only deletion. No rerun can recover that
historical serial. The final run's compressed raw and CSV remain retained.

## Active-run startup gap, 2026-10-12

The [startup evidence repair/CSV](../history/wk-runs/wk-20261011T235356Z-startup-evidence.md) found that the active full directory had actual compiler/preparation logs and guest identity while its analysis/extract still waited for a compile checkpoint or completion. No raw deletion or lost evidence occurred. The existing incomplete publisher now runs before compiler builds create raw logs; the live run receives its pending analysis and CSV immediately. Eight host evidence tests retain empty-startup and selected-guest-without-verdict controls. A recorded image is selected context, not a KVM result; completed named verdicts and closure continue to require their actual logs/audit. Compressed observation, sources and test output are under `results/wk-20261011T235356Z/startup-evidence/`. CONTRIBUTING.md remains the sole rule location.

The [October21 RT full-device source cut](../experiments/rt-live/full-device-batches-20261021/analysis.md) produces a plain `native-text-variants.json` result beside a `native-text-variants.json.gz` command receipt. Blind compression would replace the receipt with different bytes. Both original receipts remain intact; the results are compressed separately as `.json.raw.gz`. Source compilation now names its result `native-text-variants-result.json`, and the delivery archiver preserves an occupied compressed path when its bytes differ. Compare existing content before compressing raw output; retain both records on a naming collision.
