# sc-discarded-pointer-reads-20261014

Recorded 2026-10-10 from `results/sc-discarded-pointer-reads-20261014`. Run date 2026-10-14 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/DISCARDED-READ-SCREEN-20261014.md](../../archive/experiments/sc-static-calls/DISCARDED-READ-SCREEN-20261014.md):

> The three suspected discarded reads actually feed nested data loads before
> bound calls. The complete LLVM-use query changes zero interfaces; no product
> change lands. CSV. Frozen compiler
> `3b10f4307` over WK `140dbc3c1`, LLVM18.1.3/image`51a53f1c3344`;
> 4 CPUs/4096 MiB, unchanged limits. Raw: `results/sc-discarded-pointer-reads-20261014/`;
> compressed recipes, failed proposal and controls in `evidence.tar.gz`.
> Inputs reuse the119 selected WK units retained in
> `results/sc-native-descriptor-reads-20261014/evidence.tar.gz`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-discarded-pointer-reads-20261014/verdicts.json.gz`: [0].failed_subprogram=null
- `sc-discarded-pointer-reads-20261014/verdicts.json.gz`: [1].failed_subprogram=null
- `sc-discarded-pointer-reads-20261014/verdicts.json.gz`: [0].admitted=true
- `sc-discarded-pointer-reads-20261014/verdicts.json.gz`: [0].subprogram_verdicts[0].function=tsc_verify_tsc_adjust
- `sc-discarded-pointer-reads-20261014/verdicts.json.gz`: [0].subprogram_verdicts[0].raw_function=__wk_btf_7473635f7665726966795f7473635f61646a757374
- `sc-discarded-pointer-reads-20261014/verdicts.json.gz`: [1].subprogram_verdicts[0].verdict=admitted
- `sc-discarded-pointer-reads-20261014/verdicts.json.gz`: [1].own_body_verdict=admitted

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 20 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-discarded-pointer-reads-20261014/key-data.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-discarded-pointer-reads-20261014.001.csv](sc-discarded-pointer-reads-20261014.001.csv).
