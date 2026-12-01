# v-table-fields-20261010.tar.gz

Recorded 2026-10-10 from `results/v-table-fields-20261010.tar.gz`. Run date 2026-10-10 (name); workstream V; stored allocation 14,176,256 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: results/v-table-fields-20261010.tar.gz (compiler snapshots, two focused source units/stages, host checks, baseline and both KVM controls), results/v-packed-tables-20261010.tar.gz (core inputs/stage diagnostics, frozen compilers, host controls, KVM logs and baseline rejection), results/v-register-results-20261010.tar.gz (compiler snapshots, focused inputs/diagnostics, control bitcode, both KVM serial logs and stock verifier output; includes the initial wrong-name diagnostic), results/v-packed-read-checkpoint-20261010.tar.gz, results/v-frozen-pointer-reads-20261010.tar.gz. Every rule, previous differential result, regression, restriction and evidence path remains in the full table in history.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-table-fields-20261010/differential/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EINVAL
- `v-table-fields-20261010/differential/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EINVAL
- `v-table-fields-20261010/primary-units/functions-0.tsv`: rows=2
- `v-table-fields-20261010/differential-verified-console.log`: {"entry": "byte_index", "paired_cases": 4096, "differences": 0, "distinct_results": 3185}
- `v-table-fields-20261010.tar.gz:artifact-counts`: member_bytes=31447039
- `v-table-fields-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=7
- `v-table-fields-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=23

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 171 regular files and read 79 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-table-fields-20261010.tar.gz.001.csv](v-table-fields-20261010.tar.gz.001.csv).
