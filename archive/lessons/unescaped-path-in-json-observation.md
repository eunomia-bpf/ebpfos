# A path was written into JSON without escaping

A valid filesystem pathname can contain characters that require JSON escaping. Direct interpolation can turn a real observation into malformed output or change its parsed fields.

## What happened

The [July 28 readdir implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-implementation-review.md) found the cell controller emitting unescaped path fields. The [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-implementation.md) repaired every emitted path field and records warning-free/static-analyzer builds plus analyzer contracts. The [preflight review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-preflight-result-review.md) reports the corrected KVM preflight complete under `results/experiments/fxmark-readdir-preflight/20260729T081348Z-fxmark-readdir-preflight-v3/`. No pre-repair run with a quoted or control-character path is named, so this is a source-reviewed serialization defect, not an observed filesystem failure.

## Root cause

The producer reused pathname bytes as JSON syntax without encoding the representation boundary. Review directly identifies this defect.

## Options and trade-offs

Proper JSON encoding preserves valid pathnames at modest reporting effort. Restricting fixture names is simpler but narrows the tested input domain and must not become a Linux pathname restriction. A dedicated serializer reduces manual encoding errors; formatting belongs outside the measured operation. The repair preserves raw evidence, changes no stock semantics and creates no performance result.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns actual failures and useful checks; [design Measurement](../../docs/design.md) owns honest workload and timing scope. These orchestration repairs change neither Linux semantics nor stock verifier acceptance and prove no present product speed.

## Notice it early

Round-trip paths containing quotes, backslashes and control characters through the actual observation writer. Keep raw operation failure distinct from a report parse failure.

## Recurrence: an escaped newline became JSON content (2026-10-12)

The [SC analysis and CSV](../archive/experiments/sc-static-calls/ASSEMBLY-CALLER-EFFECTS-20261012.md) cite `results/sc-assembly-callers-20261012T020615Z/metadata-parse-failures.json`. Two orchestration verdict files ended with literal `\n` bytes (`5c6e`), outside the JSON object; strict parsing reported `Extra data: line 1 column 18 (char 17)`. Original files are preserved. The extract records narrowly normalized siblings; later writers serialize the object and append an actual newline. This was a report parse failure, separate from the saved compiler control exit codes, with no guest execution claim.
