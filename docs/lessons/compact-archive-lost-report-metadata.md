# Compact archival dropped metadata needed to reproduce the report

Publishing an analysis before deleting raw is insufficient if later compact archival drops the metadata that reproduces the published analysis and CSV. A later refresh can then silently remove previously measured or diagnostic fields despite preserving the main summary.

## What happened

On 2026-10-10 [4e77e96e](https://github.com/eunomia-bpf/ebpfos/commit/4e77e96e) repaired a WK host archival control. It used the active `035509` compiler checkpoint and host-test metadata with a fixture completed summary. The compact archive omitted `progress.json.gz`, `compiler-checkpoint.json.gz` and `evidence-control.json.gz`; regenerating publication dropped the host-test CSV row. The preservation list now retains these inputs plus actual batch/single-pass interruption records. After repair live and archived analysis/CSV agree exactly, and 85 WK host tests pass. These are host diagnostics, including mocked orchestration; no new stock load or runtime execution was established.

The [frozen analysis](https://github.com/eunomia-bpf/ebpfos/blob/926ae33a/docs/history/wk-runs/wk-20261010T035509Z.md) and [CSV](https://github.com/eunomia-bpf/ebpfos/blob/926ae33a/docs/history/wk-runs/wk-20261010T035509Z.csv) retain three fields missing before repair, zero afterward and exact extract equality. `results/wk-20261010T035509Z/` retains `archive-metadata-before.json.gz`, `archive-metadata-after.json.gz`, the compressed reproduction script and new test log; the prior 84-test log remains separate. The active batch's full stock/closure result was still pending.

## Root cause

The October 11 [completed-clock control and CSV](../history/wk-runs/wk-clock-retention-20261011T003940Z.md)
records a recurrence: both completed L1 compact archives omitted final cache
clocks, retaining only the earlier pre-report snapshots. Actual raw metrics
show 8,073.508889s and 6,217.766635s; losing them would erase the distinction
after raw retention. A derived three-field `completed-clock.json.gz` now
preserves the measured clock and its scope through first publication/retention,
before cache pruning. It is produced only from `complete=true`; large GC
manifests are omitted. Both real live/archived analysis and CSV pairs agree
exactly after repair; six focused evidence tests and 130 full host tests pass.
No new KVM or admission follows from this metadata repair, and the few-minute
changed-rule target remains unmet.

The compact metadata list predated report inputs for partial checkpoints and host controls. Source inspection and the before/after control show that archival and report generation disagreed about which records remained necessary. This differs from deleting raw before publication: here a retained compact representation could not reproduce the existing publication.

## Options and trade-offs

Keeping all raw protects recoverability at substantial shared-disk cost. Retaining the report's actual small inputs preserves existing output at modest storage and maintenance effort. Keeping only a completed summary is simpler but loses partial, interruption and host-diagnostic distinctions. Storing just rendered documents prevents their accidental disappearance but cannot reproduce their calculations. The chosen existing-metadata repair fits [Design P9/Measurement](../design.md) and changes no Linux behavior, stock verifier policy or runtime speed. The fixture equality control is evidence for this observed report bug, not an extra product identity gate.

## Decision and rule location

[WK retention](../../experiments/wk-whole-kernel/retention.py) owns the compact metadata list, and [WK evidence](../../experiments/wk-whole-kernel/evidence.py) reads live or archived inputs. [AGENTS.md Execution evidence](../../AGENTS.md) owns publication before deletion. Published incomplete observations remain explicitly incomplete after archival.

## Notice it early

Render a report from live inputs and from the compact archive, comparing the actual analysis/CSV before removing payloads. Include partial compiler checkpoints, host controls and interruption records; a successful completed-summary-only fixture would miss this defect. Check phase scope separately from archival equality.

## Related lessons

[Publication before deletion](raw-retention-before-data-publication.md), [interrupted replay](interrupted-replay-request.md), [reader restart publication](reader-restart-unpublished-records.md), [archive overlay order](archive-overlay-order.md), [disk pressure](disk-pressure.md).
