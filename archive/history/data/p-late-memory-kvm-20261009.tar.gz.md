# p-late-memory-kvm-20261009.tar.gz

Recorded 2026-10-10 from `results/p-late-memory-kvm-20261009.tar.gz`. Run date 2026-10-09 (name); workstream P.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p late memory kvm 20261009. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-late-memory-kvm-20261009/p-late-arithmetic-kvm-20261009/admission-verifier.log`: processed 588 insns (limit 1000000) max_states_per_insn 3 total_states 24 peak_states 24 mark_read 0
- `p-late-memory-kvm-20261009/p-late-arithmetic-kvm-20261009/bpf-verifier.log`: processed 588 insns (limit 1000000) max_states_per_insn 3 total_states 24 peak_states 24 mark_read 0
- `p-late-memory-kvm-20261009/p-late-arithmetic-kvm-20261009/compiler-identity.json`: compiler_source.abi_debug_pass.cpp=d6a10c1de9650a7dab241854b1ff6203f51fc84b28d9b169e93e88281c11a157
- `p-late-memory-kvm-20261009.tar.gz:artifact-counts`: regular_files=101
- `p-late-memory-kvm-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=8

These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 101 regular files and read 74 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-late-memory-kvm-20261009.tar.gz.001.csv](p-late-memory-kvm-20261009.tar.gz.001.csv).
## Retention

Raw removed after this analysis and its CSV were pushed (commit `b56fc456`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
