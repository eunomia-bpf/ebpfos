# v-scalar-access-group-20261014

Recorded 2026-10-10 from `results/v-scalar-access-group-20261014`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/SOURCE-SLOT-READ-SLICES-20261014.md](../../../experiments/v-verifier/SOURCE-SLOT-READ-SLICES-20261014.md):

> LLVM18.1.3/BPFv3; L1 `533673dfcfd0`, separate native `b068d04e3e74`. Compressed raw: `results/v-scalar-access-group-20261014/`, including compiler/source snapshots, commands and initial failed cache-selection, host-control and pointer-OR attempts. The CSV records their separate scopes. No containing WK full-run gain is claimed.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-scalar-access-group-20261014/differential/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-scalar-access-group-20261014/differential/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-scalar-access-group-20261014/initial-exclusion-counts.json.gz`: assertion_passed=false
- `v-scalar-access-group-20261014/artifact-hashes.json.gz`: initial-exclusion-counts.json.gz=4d2ec5e69a05d1fd646e2523f6eeee8cf8261f766ca8864a19bb7e0b9a467330
- `v-scalar-access-group-20261014/differential-final/stock-verifier.log.gz`: processed 561 insns (limit 1000000) max_states_per_insn 2 total_states 27 peak_states 27 mark_read 0
- `v-scalar-access-group-20261014/differential/bpf-kvm.log.gz`: libbpf: failed to load object '/program.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 64 regular files and read 27 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-scalar-access-group-20261014/key-data.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-scalar-access-group-20261014.001.csv](v-scalar-access-group-20261014.001.csv).
