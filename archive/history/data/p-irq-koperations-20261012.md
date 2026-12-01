# p-irq-koperations-20261012

Recorded 2026-10-10 from `results/p-irq-koperations-20261012`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p irq koperations 20261012. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-irq-koperations-20261012/load-controls.log`: CONTROL,leaked,rejected,22,"BPF_EXIT instruction in main prog cannot be used inside bpf_local_irq_save-ed region"
- `p-irq-koperations-20261012/load-controls.log`: CONTROL,uninitialized_restore,rejected,22,"expected an initialized irq flag as arg#0"
- `p-irq-koperations-20261012/kernel-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#6)
- `p-irq-koperations-20261012/load-controls.log`: CONTROL,balanced,accepted,0,"processed 8 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0"
- `p-irq-koperations-20261012/load-controls.log`: CONTROL,nested,accepted,0,"processed 14 insns (limit 1000000) max_states_per_insn 0 total_states 1 peak_states 1 mark_read 0"
- `p-irq-koperations-20261012/load-controls/verifier.log.gz`: processed 7 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `p-irq-koperations-20261012/load-controls/verifier.log.gz`: CONTROL_BEGIN ordinary_descriptor admitted=0 errno=13 expected=0 executed=0
- `p-irq-koperations-20261012/load-controls/verifier.log.gz`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 76 regular files and read 39 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-irq-koperations-20261012.001.csv](p-irq-koperations-20261012.001.csv).
