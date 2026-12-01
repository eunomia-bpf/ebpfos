# v-private-integer-state-20261013

Recorded 2026-10-10 from `results/v-private-integer-state-20261013`. Run date 2026-10-13 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/PRIVATE-INTEGER-STATE-20261013.md](../../../experiments/v-verifier/PRIVATE-INTEGER-STATE-20261013.md):

> CSV cites compressed raw
> `results/v-private-integer-state-20261013/`:20 scoped loads, exact selected
> WK184705 sources/tools and both execution families. It retains the earlier
> packet-offset and1,000,001-instruction failures and the first differential's
> pointer-select refusal at24. WK alone measures the containing whole-run gain.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-private-integer-state-20261013/reader-differential/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-private-integer-state-20261013/reader-differential/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-private-integer-state-20261013/final-artifact-hashes.json.gz`: loop-counts-read-qualification.so=3a792e50a144f953143422e1b5d78140985cebe4784f2a8a8045b6bdd87f070c
- `v-private-integer-state-20261013/final-artifact-hashes.json.gz`: loop-counts-numeric.so=328b2efa1a01e04a0d74d4e3c1e6a679463d3f527bef94b0c0d14917662cb3a9
- `v-private-integer-state-20261013/final-artifact-hashes.json.gz`: loop-counts-early-read.so=a8c6b73d0e53149ad2708be91c0227600193e2c9210ad52b56cf4f00807db377
- `v-private-integer-state-20261013/reader-differential-bits/stock-verifier.log.gz`: processed 345 insns (limit 1000000) max_states_per_insn 1 total_states 22 peak_states 22 mark_read 0
- `v-private-integer-state-20261013/reader-differential-bits/bpf-kvm.log.gz`: ADMITTED btf=13 functions=6 globals=6 instructions=218
- `v-private-integer-state-20261013/reader-differential-bits/bpf-kvm.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 1059864 (timeout)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 90 regular files and read 49 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-private-integer-state-20261013.001.csv](v-private-integer-state-20261013.001.csv).
