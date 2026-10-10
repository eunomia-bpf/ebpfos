# A saved-load audit queried an admission field the report did not contain

A readback audit must inspect the actual named-body verdict fields. An invented evidence field can break the audit after a successful load, without changing the loader's result or establishing that the compiled source body was checked.

## What happened

On 2026-10-10 [152548ca](https://github.com/eunomia-bpf/ebpfos/commit/152548ca8d054900d17334d55275917d8c0e8692) published WK's completed-record compression control. The first independent readback stopped with `KeyError: 'own_body_evidence'` after reconstructing the saved `to_ratio` result. The retained `audit-first-attempt.log.gz` identifies the failing assertion. The corrected audit compares actual `global_root_verified` and `subprogram_verdicts`, recovers all six identical tars/members and confirms the separate ordinary-harness named-body admission. [Complete analysis and CSV](../history/wk-runs/wk-20261010T110731Z-result-compression.md), raw `results/wk-20261010T110731Z/result-compression/`. The corrected audit makes zero new compiler/KVM calls; the load result belongs to the earlier real guest, whose entry was never executed.

## Root cause

The audit assumed a schema field absent from both produced and saved rows. A load return alone is also a different fact from the actual source subprogram's verdict; correcting the key had to preserve that distinction rather than compare only process status. The original traceback establishes a host audit error, not a compiler or stock-verifier rejection.

## Options and trade-offs

Using the existing named-body fields is a small reporting correction and preserves the loaded source identity and verdict scope. Removing the comparison would let a transport check stop before validating the measured body; synthesizing an evidence flag would compare invented data. Repeating KVM is unnecessary when complete saved triplets can answer this audit. This has no Linux semantic, verifier-budget or runtime effect and fits [Design Measurement/P9](../design.md). The reported 0.724-second readback is host audit time, not new admission or kernel performance.

## Decision and rule location

The corrected saved-record audit and its failed first attempt remain with the primary analysis. [AGENTS.md Execution evidence](../../AGENTS.md#execution-evidence) owns honest claims and retained extracts; WK's existing verdict parser owns the named-body fields. This adds no product gate or parallel verifier.

## Notice it early

Inspect the actual parser row before writing a readback assertion. Compare the named source-body verdict and complete subprogram results, keeping load status, entry execution and closure completeness distinct. A host parser exception does not invalidate or reproduce a guest result by itself.

## Related lessons

[Completed-record compression](result-transport-compression.md), [load group versus named body](missing-load-group-bodies.md), [report field-name mismatch](mc-index-extract-used-wrong-function-key.md).
