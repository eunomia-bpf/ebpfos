# v-record-field-bounds-20261011

Recorded 2026-10-10 from `results/v-record-field-bounds-20261011`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is v record field bounds 20261011. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-record-field-bounds-20261011/differential-prototype-mismatch/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EINVAL
- `v-record-field-bounds-20261011/differential-prototype-mismatch/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EINVAL
- `v-record-field-bounds-20261011/identity.json`: compiler_sha256.loop-counts.so=fcdfd7aa2c4b9b276eff11a330984bfa65d2b701e06ada0ade92c848f1b9fc7a
- `v-record-field-bounds-20261011/summary.json`: [0].error=null
- `v-record-field-bounds-20261011/summary.json`: [1].error=null
- `v-record-field-bounds-20261011/differential-prototype-mismatch/bpf-kvm.log`: libbpf: failed to load object '/program.o'
- `v-record-field-bounds-20261011/differential-prototype-mismatch/stock-verifier.log`: Caller passes invalid args into func#1 ('__wk_btf_6669656c645f636f6e666967757265')
- `v-record-field-bounds-20261011/differential-prototype-mismatch/stock-verifier.log`: processed 5 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 362 regular files and read 72 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-record-field-bounds-20261011.001.csv](v-record-field-bounds-20261011.001.csv).
