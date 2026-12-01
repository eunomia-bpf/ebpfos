# v-numeric-result-readers-20261014.tar.gz

Recorded 2026-10-10 from `results/v-numeric-result-readers-20261014.tar.gz`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/NUMERIC-RESULT-READERS-20261014.md](../../../experiments/v-verifier/NUMERIC-RESULT-READERS-20261014.md):

> Key 124-body CSV. Raw `results/v-numeric-result-readers-20261014/`: `owned-source.tar.gz` retains the exact rule/control sources; `checks.tar.gz` retains selected source references, compiler snapshots, all setup/host attempts and classification; `final/records.json.gz`, objects and KVM archive retain the six final verdicts; `differential/` contains both guest logs and comparison. Earlier attempts retain a changed live pass-list refusal and mixed old reader consumers; rebuilding `types`, `loop-counts`, `arg-packets` and extraction from one frozen source, with saved stages, exercises the rule. No whole-image run launched. VMA callbacks 151/152 and the ACPI indexed writer remain rejected.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-numeric-result-readers-20261014/differential/stock-verifier.log.gz`: arg#0 type tag is not supported in static functions
- `v-numeric-result-readers-20261014/differential/stock-verifier.log.gz`: processed 526 insns (limit 1000000) max_states_per_insn 2 total_states 22 peak_states 22 mark_read 0
- `v-numeric-result-readers-20261014/differential/bpf-kvm.log.gz`: ADMITTED btf=13 functions=12 globals=10 instructions=471
- `v-numeric-result-readers-20261014/differential/bpf-kvm.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 1442527 (timeout)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 33 regular files and read 16 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-numeric-result-readers-20261014.tar.gz.001.csv](v-numeric-result-readers-20261014.tar.gz.001.csv).
