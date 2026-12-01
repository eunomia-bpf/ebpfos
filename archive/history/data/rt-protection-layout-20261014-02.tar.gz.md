# rt-protection-layout-20261014-02.tar.gz

Recorded 2026-10-10 from `results/rt-protection-layout-20261014-02.tar.gz`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/protection-layout-analysis.md](../../archive/experiments/rt-component-runtime/protection-layout-analysis.md):

> Attempts cite all five raw roots. The second
> layout attempt, `results/rt-protection-layout-20261014-02/`, stops before any
> guest on a syntax error in the new host test; its corrected test passes with
> the retained actual tools. Final source, failed test and corrected test are
> kept separately. Neither host setup failure is verifier admission evidence.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-protection-layout-20261014-02/open-selection.json.gz`: [0].failed_subprogram=null
- `rt-protection-layout-20261014-02/open-selection.json.gz`: [1].failed_subprogram=null
- `rt-protection-layout-20261014-02/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-protection-layout-20261014-02/open-selection.json.gz`: [0].admitted=true
- `rt-protection-layout-20261014-02/host-mutable-union.log.gz`: SyntaxError: unterminated string literal (detected at line 29)
- `rt-protection-layout-20261014-02/failure.log.gz`: RuntimeError: host-mutable-union:   File "/workspaces/repository/tools/componentizer/migrate/test_mutable_union_graph.py", line 29
- `rt-protection-layout-20261014-02/failure.log.gz`: SyntaxError: unterminated string literal (detected at line 29)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 97 regular files and read 28 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-protection-layout-20261014-02.tar.gz.001.csv](rt-protection-layout-20261014-02.tar.gz.001.csv).
