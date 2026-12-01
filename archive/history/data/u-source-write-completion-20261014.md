# u-source-write-completion-20261014

Recorded 2026-10-10 from `results/u-source-write-completion-20261014`. Run date 2026-10-14 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/source-write-completion-20261014/analysis.md](../../archive/experiments/u-imports/source-write-completion-20261014/analysis.md):

> Raw: `results/u-source-write-completion-20261014/`, including final `scope-*` triplets, all failed candidates, source/cache mappings, final compiler/tool snapshots, loaded objects, before/after IR diagnostics, host controls, guest commands/serial logs and execution records. The sole U build stayed below200MiB; per-function IR is deleted after checking each phase. No canonical IR, BTF or image is copied. After this report and extracts are pushed, the build tree is removed and compressed evidence retained.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-source-write-completion-20261014/scope-1439-before.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EACCES
- `u-source-write-completion-20261014/scope-1439-before.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EACCES
- `u-source-write-completion-20261014/scope-1439-before.load.log.gz`: libbpf: failed to load object '/1439-before.o'
- `u-source-write-completion-20261014/scope-10562-after.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EACCES
- `u-source-write-completion-20261014/scope-10562-after.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EACCES
- `u-source-write-completion-20261014/scope-10562-after.load.log.gz`: libbpf: failed to load object '/10562-after.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 245 regular files and read 79 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-source-write-completion-20261014.001.csv](u-source-write-completion-20261014.001.csv).
