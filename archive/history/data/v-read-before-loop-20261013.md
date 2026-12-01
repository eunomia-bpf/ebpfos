# v-read-before-loop-20261013

Recorded 2026-10-10 from `results/v-read-before-loop-20261013`. Run date 2026-10-13 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/READ-ABI-BEFORE-LOOPS-20261013.md](../../../experiments/v-verifier/READ-ABI-BEFORE-LOOPS-20261013.md):

> **VMA remains unresolved:** its last real-caller checks reject scalar
> parent/child reloads at instruction12 before rotate. No closure gain is claimed.
>
> CSV cites compressed raw
> `results/v-read-before-loop-20261013/`, exact recipes, artifacts and diagnostics.
> LLVM18.1.3; selected units only. WK owns the next containing full-run delta.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-read-before-loop-20261013/host-errors.json.gz`: errors[0]=ModuleNotFoundError: No module named test_abi_frame_types (corrected with PYTHONPATH=tools/componentizer)
- `v-read-before-loop-20261013/host-errors.json.gz`: errors[1]=Expected read_chain_loads=75, actual78 on both frozen WK and pushed V plugins
- `v-read-before-loop-20261013/host-errors.json.gz`: errors[2]=Count-adjusted diagnostic retains stale exclusion: AssertionError integer_escape
- `v-read-before-loop-20261013/differential/stock-verifier.log.gz`: processed 2795 insns (limit 1000000) max_states_per_insn 4 total_states 99 peak_states 86 mark_read 0
- `v-read-before-loop-20261013/differential/bpf-kvm.log.gz`: ADMITTED btf=13 functions=7 globals=13 instructions=357
- `v-read-before-loop-20261013/differential/bpf-kvm.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 836358 (timeout)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 45 regular files and read 29 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-read-before-loop-20261013.001.csv](v-read-before-loop-20261013.001.csv).
