# Published analysis bundles omitted their replay inputs

A tracked summary and analyzer are insufficient for reproducible analysis when raw inputs are absent or the manifest points only to one host’s absolute paths.

## What happened

The July 28 [repository recheck](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-repository-organization-recheck.md) found the Agent formal-V3 publication lacked top-level raw observations and required artifact/source-oracle inputs. The [RQ3 publication bundle](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-agent-workspace-rq3-publication-bundle.md) also replaced host-specific absolute manifest paths with portable captured inputs and retained tested source via git show. Its aggregate was the exact concatenation of three boots. These documents report bundle repair and host replay checks; this collection does not claim an independently executed fresh-clone KVM run.

## Root cause

The publication boundary captured outputs without the complete input set needed by the published consumer, and some input references depended on the producing checkout.

## Options and trade-offs

Track the small raw records and source/oracle inputs actually required for analysis, with paths relative to the bundle, at modest repository cost. Keeping only plots saves space but prevents recomputation. Copying all binaries, canonical IR or images is unnecessary and conflicts with the shared-disk constraint; compress large raw outputs and retain their original identity. Capturing tested historical source prevents a later dirty checkout from silently substituting another oracle. Replay verifies the published calculation, not Linux execution, stock admission or a new performance run.

## Decision and rule location

The historical bundles were repaired and replayed within their stated host scope. [Design Measurement](../design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own matching inputs and bounded claims; this does not restore retired signature/provenance gates.

## Notice it early

Run the published analyzer from a different working directory with only the declared bundle. List every file it opens and distinguish replay inputs from optional inspection artifacts.

The October 10 raw-retirement review distinguished actual input readers from historical evidence pointers. The [idiom report writer](../../experiments/m2-busybox-set/idiom-census.py) formats the retained ledgers' `source_evidence` paths; it does not open those archives. Those evidence pointers now lead to the existing analysis/CSV records, with all other parsed ledger fields preserved, so published raw can be retired without breaking the report references. In contrast, [SC ranking](../../experiments/sc-static-calls/rank-calls.py) opens the core archive, and [wait-caller reporting](../../experiments/m2-busybox-set/wait_callers.py) reads saved liveness data; those inputs remain retained. The [data index](../history/data/INDEX.md) records retirement and holds. A path mentioned by a report is not automatically a replay input; inspect the consumer before deciding what raw must stay. The P batch publisher and wait-effect generator also only format their historical family evidence paths; those now point to the published records. Nested verifier evidence retains the original archive member alongside its record path; the measured verdicts and image identities are unchanged. This review changed storage and documentation only, with no new guest execution or admission claim.
