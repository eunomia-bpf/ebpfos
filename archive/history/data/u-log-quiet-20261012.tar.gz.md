# u-log-quiet-20261012.tar.gz

Recorded 2026-10-10 from `results/u-log-quiet-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/log-quiet-20261012.md](../../archive/experiments/u-imports/log-quiet-20261012.md):

> Raw: `results/u-log-quiet-20261012/`, compressed exact loader source/build
> command, all five actual after-attempt records, genuine before rejection,
> guest command/serial/results and host/parser controls. Both exact objects and
> authorities are retained by the preceding bitmap analysis; images stay in
> place. The native comparison is separately cited there, not repeated here.
> The CSV records object/loader hashes and every level/capacity/verdict field.
> The resume control emits an existing Python file-close ResourceWarning;
> its assertions pass and no compiler or guest is invoked by that host control.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-log-quiet-20261012/actual-parser-readback.json.gz`: [0].subprogram_verdicts[0].verdict=rejected
- `u-log-quiet-20261012/actual-parser-readback.json.gz`: [0].failed_subprogram=xfeature_get_offset
- `u-log-quiet-20261012/actual-parser-readback.json.gz`: [0].admitted=false
- `u-log-quiet-20261012/actual-parser-readback.json.gz`: [0].subprogram_verdicts[0].function=xfeature_get_offset
- `u-log-quiet-20261012/actual-parser-readback.json.gz`: [0].subprogram_verdicts[0].raw_function=__wk_btf_78666561747572655f6765745f6f6666736574
- `u-log-quiet-20261012/core-before.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-log-quiet-20261012/core-before.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-log-quiet-20261012/core-before.log.gz`: libbpf: failed to load object '/before.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 24 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-log-quiet-20261012.tar.gz.001.csv](u-log-quiet-20261012.tar.gz.001.csv).
