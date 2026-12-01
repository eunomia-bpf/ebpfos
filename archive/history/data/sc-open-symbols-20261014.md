# sc-open-symbols-20261014

Recorded 2026-10-10 from `results/sc-open-symbols-20261014`. Run date 2026-10-14 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/OPEN-SYMBOL-GROUP-20261014.md](../../archive/experiments/sc-static-calls/OPEN-SYMBOL-GROUP-20261014.md):

> LLVM 18.1.3; frozen WK `bd50987d7b37` plus initializer repair `e88632190`;
> image `2922b6f3174a`, BTF `1e8a7570b1a3`, four CPUs / 4,096 MiB, unchanged
> budgets. Raw commands, paired objects/triplets, scoped inputs and snapshots:
> `results/sc-open-symbols-20261014/`. WK containing barrier table and closure
> count remain pending; no execution differential or full-run gain is claimed.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-open-symbols-20261014/symbol-records.json.gz`: [0].failed_subprogram=null
- `sc-open-symbols-20261014/symbol-records.json.gz`: [1].failed_subprogram=null
- `sc-open-symbols-20261014/actual-driver-inputs.json.gz`: inc_rlimit_get_ucounts.record=c8ca4d02261c22599c8a8493bb99a433d0ee3d9c01ceb5dca96e184514a216ae
- `sc-open-symbols-20261014/actual-driver-inputs.json.gz`: inc_rlimit_get_ucounts.source=2759f815b2b4b0dc90f9c0e3bcbd632d182e663d563d84f844a3f83dcfd3f6c2
- `sc-open-symbols-20261014/actual-driver-inputs.json.gz`: inc_rlimit_get_ucounts.driver_output=a93a4e997e894ce786b97e759a3c4b2dd3f8b7b687770f866540bad96ae3fe18
- `sc-open-symbols-20261014/measured.json.gz`: [53].after.own_body_verdict=not_checked
- `sc-open-symbols-20261014/measured.json.gz`: [53].after.verdict_cache_key=b8523255708a86db9b81574faa034c5ca6d9b401ee7ea17dd9153f3fc3aab291
- `sc-open-symbols-20261014/analysis.md.gz`: | Generic rule / group | Size | Functions newly admitted | Differential test |

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 133 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-open-symbols-20261014.001.csv](sc-open-symbols-20261014.001.csv), [sc-open-symbols-20261014.002.csv](sc-open-symbols-20261014.002.csv), [sc-open-symbols-20261014.003.csv](sc-open-symbols-20261014.003.csv).
