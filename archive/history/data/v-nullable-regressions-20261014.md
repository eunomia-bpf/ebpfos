# v-nullable-regressions-20261014

Recorded 2026-10-10 from `results/v-nullable-regressions-20261014`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/RETAINED-MEMORY-REQUIREMENTS-20261014.md](../../../experiments/v-verifier/RETAINED-MEMORY-REQUIREMENTS-20261014.md):

> LLVM18.1.3/BPFv3; L1 `533673dfcfd0`, separate native `b068d04e3e74`. Compressed raw: `results/v-nullable-regressions-20261014/`, including selected source closures, compiler snapshots, commands, failed intermediate attempts and actual load receipts. The old ordinal-based ACPI receipt names `acpi_ut_valid_name_char`; it supplies no evidence of the requested body's earlier admission. No whole-image run or whole-image gain is claimed.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-nullable-regressions-20261014/differential-name-check/native-kvm.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 1233619 (timeout)
- `v-nullable-regressions-20261014/differential-name-check/stock-verifier.log.gz`: processed 469 insns (limit 1000000) max_states_per_insn 2 total_states 22 peak_states 22 mark_read 0
- `v-nullable-regressions-20261014/differential-name-check/bpf-kvm.log.gz`: ADMITTED btf=13 functions=11 globals=10 instructions=230
- `v-nullable-regressions-20261014/differential/bpf-kvm.log.gz`: ADMITTED btf=13 functions=11 globals=10 instructions=230
- `v-nullable-regressions-20261014/differential/bpf-kvm.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 1242368 (timeout)
- `v-nullable-regressions-20261014/differential-initial/bpf-export-linkage.log.gz`: opt-18: unknown pass name 'ebpfos-component-subprograms'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 92 regular files and read 38 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-nullable-regressions-20261014/key-data.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-nullable-regressions-20261014.001.csv](v-nullable-regressions-20261014.001.csv).
