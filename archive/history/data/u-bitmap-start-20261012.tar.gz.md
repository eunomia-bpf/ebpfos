# u-bitmap-start-20261012.tar.gz

Recorded 2026-10-10 from `results/u-bitmap-start-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/bitmap-start-20261012.md](../../archive/experiments/u-imports/bitmap-start-20261012.md):

> Raw: `results/u-bitmap-start-20261012/`, compressed command/return-code logs,
> all failed verbose attempts, final quiet pair, serial output, guest commands,
> source/object inputs and the separate execution records. `compiler-inputs.tar.gz`
> retains scoped original preparation, both exact objects/authorities, controls
> and scalar inputs; no canonical IR, BTF or image is copied. The changed plugin
> uses a complete source snapshot at `9f51c5a40`, with only the bitmap header
> overlaid. Other compiler products and the orchestration are the frozen prior
> CPU comparison consumers; both arms use those same products. No whole-image
> compilation/admission batch runs.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-bitmap-start-20261012/quiet-before.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-bitmap-start-20261012/quiet-before.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-bitmap-start-20261012/quiet-before.log.gz`: libbpf: failed to load object '/before.o'
- `u-bitmap-start-20261012/core-prepare.log.gz`: IMPLICIT_INTEGER_RESULT_ABI functions=0
- `u-bitmap-start-20261012/core-prepare.log.gz`: CURSOR_RESULT_CONTRACTS functions=0
- `u-bitmap-start-20261012/core-prepare.log.gz`: FINITE_SYMBOL_RESULT_CONTRACTS functions=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 84 regular files and read 40 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-bitmap-start-20261012.tar.gz.001.csv](u-bitmap-start-20261012.tar.gz.001.csv).
