# u-map-ownership-20261011.tar.gz

Recorded 2026-10-10 from `results/u-map-ownership-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/map-ownership-20261011.md](../../archive/experiments/u-imports/map-ownership-20261011.md):

> Raw: `results/u-map-ownership-20261011/`, compressed. The `paired/` replay
> uses WK's exact cached loader, complete ELF objects, authority table and
> `094d11884` guest image (`2c01257669ea…`); the candidate uses identical
> libbpf and authority objects. Only the loader changes. Old: `-EBUSY`,
> `map is exclusively owned by another BPF program`; new: admit, 47/43/21
> loaded instructions and 2/2/3 global functions. Budgets, exclusive ownership,
> field grants and stored-value checks are unchanged. The loader clears
> `BPF_F_MMAPABLE` only on internal maps in component mode; initialization and
> rodata freeze still occur. External maps and ordinary loads retain their flags.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-map-ownership-20261011/regressions/wk-original-regressions.json.gz`: [0].failed_subprogram=null
- `u-map-ownership-20261011/regressions/wk-original-regressions.json.gz`: [1].failed_subprogram=nr_processes
- `u-map-ownership-20261011/regressions/wk-original-regressions.json.gz`: [0].admitted=false
- `u-map-ownership-20261011/regressions/wk-original-regressions.json.gz`: [0].own_body_admitted=false
- `u-map-ownership-20261011/regressions/wk-original-regressions.json.gz`: [13].subprogram_verdicts[2].subprogram=3
- `u-map-ownership-20261011/regressions/wk-original-regressions.json.gz`: [13].subprogram_verdicts[2].verdict=admitted
- `u-map-ownership-20261011/regressions/wk-original-regressions.json.gz`: [13].verdict_cache_key=1228117151022a403d0af7adb538e8b4447bd89fbca73deeff967b941d62fd29

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 116 regular files and read 40 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-map-ownership-20261011.tar.gz.001.csv](u-map-ownership-20261011.tar.gz.001.csv).
