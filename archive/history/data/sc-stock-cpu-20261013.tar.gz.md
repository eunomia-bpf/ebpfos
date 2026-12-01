# sc-stock-cpu-20261013.tar.gz

Recorded 2026-10-10 from `results/sc-stock-cpu-20261013.tar.gz`. Run date 2026-10-13 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/STOCK-CPU-20261013.md](../../archive/experiments/sc-static-calls/STOCK-CPU-20261013.md):

> # Deferred CPU-read evidence
>
> Raw: `results/sc-stock-cpu-20261013/` (compressed, retained).
> Key CSV. This records the pre-steering prototype;
> its implementation remains unpublished and is excluded from the current step.
>
> | Rule tested | Functions newly admitted | Differential test |
> |---|---|---|
> | Match the complete selected-kernel CPU-read helper body and emit stock helper 8 | 0 originals | 256 pure reads match native Linux `getcpu` on four pinned CPUs. Eleven matching/refusal controls pass. |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-stock-cpu-20261013/originals.serial.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EACCES
- `sc-stock-cpu-20261013/originals.serial.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EACCES
- `sc-stock-cpu-20261013/final-originals.identity.json.gz`: elapsed_seconds=7.5730436677113175
- `sc-stock-cpu-20261013/stock-effects.log.gz`: opt-18: unknown pass name 'ebpfos-indirect-call-analyze'
- `sc-stock-cpu-20261013/callers.json.gz`: [0].status=compiled
- `sc-stock-cpu-20261013/callers.json.gz`: [1].status=compiled
- `sc-stock-cpu-20261013/cpu-build-retry-3.log.gz`: clang-18: error: linker command failed with exit code 1 (use -v to see invocation)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 88 regular files and read 53 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-stock-cpu-20261013.tar.gz.001.csv](sc-stock-cpu-20261013.tar.gz.001.csv).
