# p-native-scalar-effects-20261013

Recorded 2026-10-10 from `results/p-native-scalar-effects-20261013`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-scalar-effects-20261013.md](../../../experiments/p-asm-files/native-scalar-effects-20261013.md):

> # Fixed scalar effects at native calls
>
> Raw: `results/p-native-scalar-effects-20261013/` (compressed).
> Key data and affected callers.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Derive complete fixed scalar parameter accesses from retained native bodies; check every caller storage domain | 0; WK pending. 550 false writer obligations removed in 57/60 scoped callers | 45 host controls pass; caller instructions unchanged by LLVM comparison; no new KVM or native-entry differential |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-native-scalar-effects-20261013/import-failure.log.gz`: ImportError: dynamic module does not define module export function (PyInit_types)
- `p-native-scalar-effects-20261013/memory-tests.log.gz`: complete fixed scalar accesses; escapes, dynamic/global/atomic/opaque/stack effects and ABI mismatch refuse: 11 controls pass
- `p-native-scalar-effects-20261013/before.json.gz`: scoped_unknown_writes[0].reason=unmapped_code_residence
- `p-native-scalar-effects-20261013/memory-tests.log.gz`: actual retained provider: 6 controls pass
- `p-native-scalar-effects-20261013/csv-whitespace-failure.log.gz`: +scoped caller,update_pmu_cap,25,45,20,scope-summary.json.gz
- `p-native-scalar-effects-20261013/csv-whitespace-failure.log.gz`: +scoped caller,xfeature_size,5,5,0,scope-summary.json.gz
- `p-native-scalar-effects-20261013/csv-whitespace-failure.log.gz`: +scoped caller,zhaoxin_pmu_init,5,36,31,scope-summary.json.gz

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 65 regular files and read 37 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-scalar-effects-20261013.001.csv](p-native-scalar-effects-20261013.001.csv).
