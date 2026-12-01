# u-percpu-retirement-20261010.tar.gz

Recorded 2026-10-10 from `results/u-percpu-retirement-20261010.tar.gz`. Run date 2026-10-10 (name); workstream U; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/lessons/separate-extractions-duplicate-state.md](../../../docs/lessons/separate-extractions-duplicate-state.md):

> Failed and corrected commands are in `results/u-percpu-retirement-20261010.tar.gz`; the frozen U report records seven host controls/1,436 checks and builds of both compiler consumers for the overall retirement step. Those totals do not establish stock admission, per-CPU section-base production or execution of these extracted functions. This workstream did not rerun the control.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-percpu-retirement-20261010/arguments-input.log`: error: Linking globals named '__per_cpu_offset': symbol multiply defined!
- `u-percpu-retirement-20261010/units-build.log`: tools/componentizer/whole_kernel/../idioms/../btf_image.h:4:10: fatal error: 'bpf/btf.h' file not found
- `u-percpu-retirement-20261010/host-tests.json`: [0].elapsed_s=4.810941679403186
- `u-percpu-retirement-20261010/missing-argument-tests.json`: [0].elapsed_s=4.810941679403186
- `u-percpu-retirement-20261010.tar.gz:artifact-counts`: regular_files=30
- `u-percpu-retirement-20261010.tar.gz:artifact-counts`: member_bytes=29761

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 30 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-percpu-retirement-20261010.tar.gz.001.csv](u-percpu-retirement-20261010.tar.gz.001.csv).
