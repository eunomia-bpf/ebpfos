# sc-null-pointer-paths-20261012T042833Z.tar.gz

Recorded 2026-10-10 from `results/sc-null-pointer-paths-20261012T042833Z.tar.gz`. Run date 2026-10-12T04:28:33Z (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/NULL-POINTER-PATHS-20261012.md](../../archive/experiments/sc-static-calls/NULL-POINTER-PATHS-20261012.md):

> Scoped key CSV,
> current priority and ranking CSVs.
> Raw `results/sc-null-pointer-paths-20261012T042833Z/` is retained as
> `results/sc-null-pointer-paths-20261012T042833Z.tar.gz`: commands, setup
> failures, frozen dependencies, completed queries, withdrawn diff,
> generic controls, saved-report reader and input receipts.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-null-pointer-paths-20261012T042833Z/published-canonical-inputs-tmp.md`: At 05:27 UTC on October 4, [the whole October 4 V checkpoint](https://github.com/eunomia-bpf/ebpfos/blob/b320bebdbed3a90b1c17bffca1c45127127d3ceb/experiments/v-verifier/STATUS.md) records another consumer interruption: V started its corrected full run with the committed machine pass, but shared /tmp/p-atomicxor8-20261003/ IR and image disappeared before the splitter could read the IR. results/v-native-initializer-999-20261003/inventory.log records failed setup, with no guest result. The six standard dead-entry retry admissions were not rerun for that rule. The last completed combined count stayed 260 BPF objects/101 stock admissions
- `sc-null-pointer-paths-20261012T042833Z/published-canonical-inputs-tmp.md`: any new admission result (`batch-failure.json.gz`). The source objects now
- `sc-null-pointer-paths-20261012T042833Z/after-controls.log`: Private caller paths retain scalar/CFG and exact NULL-edge correlations; unknown, public, escaped, frozen, feasible NULL paths and callback inputs refuse: pass
- `sc-null-pointer-paths-20261012T042833Z/published-NULL-POINTER-PATHS-20261012.md`: | Rule | Functions newly admitted | Differential test |
- `sc-null-pointer-paths-20261012T042833Z/published-NULL-POINTER-PATHS-20261012.md`: | Exact NULL actual cannot enter a private helper's non-NULL output path (candidate withdrawn) | None measured; both unknown `desc_read` stores remain unchanged | Paired host analysis verifies eleven named bodies and returns identical classifications; generic caller controls pass; no KVM |
- `sc-null-pointer-paths-20261012T042833Z/summary.json`: top_unknown_writers[12].reason=opaque_call_memory_effect
- `sc-null-pointer-paths-20261012T042833Z/summary.json`: top_unknown_writers[13].reason=unmapped_code_residence
- `sc-null-pointer-paths-20261012T042833Z/summary.json`: top_unknown_writers[14].reason=memory_intrinsic

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 405 regular files and read 59 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-null-pointer-paths-20261012T042833Z/after.json: JSON parsing failed; preserved diagnostic lines only
- sc-null-pointer-paths-20261012T042833Z/before.json: JSON parsing failed; preserved diagnostic lines only

CSV extracts: [sc-null-pointer-paths-20261012T042833Z.tar.gz.001.csv](sc-null-pointer-paths-20261012T042833Z.tar.gz.001.csv).
