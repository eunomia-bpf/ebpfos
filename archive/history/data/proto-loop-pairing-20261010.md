# proto-loop-pairing-20261010

Recorded 2026-10-10 from `results/proto-loop-pairing-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 4,866,048 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/loops/loop-pairing/README.md](../../../experiments/proto/archive/loops/loop-pairing/README.md):

> **Data:** results.csv contains the eight measured verdicts,
> counts, state statistics, JIT sizes, coverage and IR constants (under 1 MB).
> `rc=0` means loaded; `global_linkage=1` means independently checked global.
> **Raw path:** results/proto-loop-pairing-20261010/
> contains ~4.4 MiB of compressed sources, IR, objects/disassembly, commands, full KVM
> serial/archive and verifier logs, translated BPF, comparisons and audit.
> Canonical image/library read in place; no whole-image compilation or load.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-loop-pairing-20261010/static_paired_ascending-verifier.txt.gz`: processed 330 insns (limit 1000000) max_states_per_insn 5 total_states 22 peak_states 22 mark_read 0
- `proto-loop-pairing-20261010/global_single_ascending-loader.txt.gz`: result mode=1 load_rc=0 errno=22 comparisons=4096 translated_slots=71 jit_bytes=372
- `proto-loop-pairing-20261010/global_paired_descending-loader.txt.gz`: result mode=7 load_rc=0 errno=22 comparisons=4096 translated_slots=81 jit_bytes=414
- `proto-loop-pairing-20261010/global_single_descending-verifier.txt.gz`: processed 442 insns (limit 1000000) max_states_per_insn 4 total_states 14 peak_states 14 mark_read 0
- `proto-loop-pairing-20261010:artifact-counts`: regular_files=79
- `proto-loop-pairing-20261010:artifact-counts`: member_bytes=4625639

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 79 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-loop-pairing-20261010.001.csv](proto-loop-pairing-20261010.001.csv), [proto-loop-pairing-20261010.002.csv](proto-loop-pairing-20261010.002.csv), [proto-loop-pairing-20261010.003.csv](proto-loop-pairing-20261010.003.csv), [proto-loop-pairing-20261010.004.csv](proto-loop-pairing-20261010.004.csv), [proto-loop-pairing-20261010.005.csv](proto-loop-pairing-20261010.005.csv), [proto-loop-pairing-20261010.006.csv](proto-loop-pairing-20261010.006.csv), [proto-loop-pairing-20261010.007.csv](proto-loop-pairing-20261010.007.csv), [proto-loop-pairing-20261010.008.csv](proto-loop-pairing-20261010.008.csv), [proto-loop-pairing-20261010.009.csv](proto-loop-pairing-20261010.009.csv), [proto-loop-pairing-20261010.010.csv](proto-loop-pairing-20261010.010.csv), [proto-loop-pairing-20261010.011.csv](proto-loop-pairing-20261010.011.csv), [proto-loop-pairing-20261010.012.csv](proto-loop-pairing-20261010.012.csv), [proto-loop-pairing-20261010.013.csv](proto-loop-pairing-20261010.013.csv), [proto-loop-pairing-20261010.014.csv](proto-loop-pairing-20261010.014.csv), [proto-loop-pairing-20261010.015.csv](proto-loop-pairing-20261010.015.csv), [proto-loop-pairing-20261010.016.csv](proto-loop-pairing-20261010.016.csv), [proto-loop-pairing-20261010.017.csv](proto-loop-pairing-20261010.017.csv), [proto-loop-pairing-20261010.018.csv](proto-loop-pairing-20261010.018.csv), [proto-loop-pairing-20261010.019.csv](proto-loop-pairing-20261010.019.csv), [proto-loop-pairing-20261010.020.csv](proto-loop-pairing-20261010.020.csv), [proto-loop-pairing-20261010.021.csv](proto-loop-pairing-20261010.021.csv), [proto-loop-pairing-20261010.022.csv](proto-loop-pairing-20261010.022.csv), [proto-loop-pairing-20261010.023.csv](proto-loop-pairing-20261010.023.csv), [proto-loop-pairing-20261010.024.csv](proto-loop-pairing-20261010.024.csv), [proto-loop-pairing-20261010.025.csv](proto-loop-pairing-20261010.025.csv), [proto-loop-pairing-20261010.026.csv](proto-loop-pairing-20261010.026.csv), [proto-loop-pairing-20261010.027.csv](proto-loop-pairing-20261010.027.csv), [proto-loop-pairing-20261010.028.csv](proto-loop-pairing-20261010.028.csv), [proto-loop-pairing-20261010.029.csv](proto-loop-pairing-20261010.029.csv), [proto-loop-pairing-20261010.030.csv](proto-loop-pairing-20261010.030.csv), [proto-loop-pairing-20261010.031.csv](proto-loop-pairing-20261010.031.csv), [proto-loop-pairing-20261010.032.csv](proto-loop-pairing-20261010.032.csv), [proto-loop-pairing-20261010.033.csv](proto-loop-pairing-20261010.033.csv), [proto-loop-pairing-20261010.034.csv](proto-loop-pairing-20261010.034.csv), [proto-loop-pairing-20261010.035.csv](proto-loop-pairing-20261010.035.csv).
