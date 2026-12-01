# proto-call-bound-mask-placement-20261010

Recorded 2026-10-10 from `results/proto-call-bound-mask-placement-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 3,076,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/call-bound-mask-placement/README.md](../../../experiments/proto/archive/native-abi/call-bound-mask-placement/README.md):

> **Evidence:** compressed sources, IR/objects, byte comparisons, builds, KVM/verifier logs and native results (~2.7 MiB). Canonical image/library read in place; no canonical copies or whole-image batch.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-call-bound-mask-placement-20261010/static_callee_ascending-loader.txt.gz`: result mode=2 load_rc=0 errno=22 comparisons=4096 translated_slots=71 jit_bytes=371
- `proto-call-bound-mask-placement-20261010/global_caller_ascending-verifier.txt.gz`: processed 381 insns (limit 1000000) max_states_per_insn 3 total_states 11 peak_states 11 mark_read 0
- `proto-call-bound-mask-placement-20261010/static_caller_ascending-verifier.txt.gz`: processed 679 insns (limit 1000000) max_states_per_insn 4 total_states 23 peak_states 20 mark_read 0
- `proto-call-bound-mask-placement-20261010/global_caller_ascending-loader.txt.gz`: result mode=1 load_rc=0 errno=22 comparisons=4096 translated_slots=71 jit_bytes=372
- `proto-call-bound-mask-placement-20261010:artifact-counts`: regular_files=74
- `proto-call-bound-mask-placement-20261010:artifact-counts`: member_bytes=2839347

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 74 regular files and read 18 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [proto-call-bound-mask-placement-20261010.001.csv](proto-call-bound-mask-placement-20261010.001.csv), [proto-call-bound-mask-placement-20261010.002.csv](proto-call-bound-mask-placement-20261010.002.csv), [proto-call-bound-mask-placement-20261010.003.csv](proto-call-bound-mask-placement-20261010.003.csv), [proto-call-bound-mask-placement-20261010.004.csv](proto-call-bound-mask-placement-20261010.004.csv), [proto-call-bound-mask-placement-20261010.005.csv](proto-call-bound-mask-placement-20261010.005.csv), [proto-call-bound-mask-placement-20261010.006.csv](proto-call-bound-mask-placement-20261010.006.csv), [proto-call-bound-mask-placement-20261010.007.csv](proto-call-bound-mask-placement-20261010.007.csv), [proto-call-bound-mask-placement-20261010.008.csv](proto-call-bound-mask-placement-20261010.008.csv), [proto-call-bound-mask-placement-20261010.009.csv](proto-call-bound-mask-placement-20261010.009.csv), [proto-call-bound-mask-placement-20261010.010.csv](proto-call-bound-mask-placement-20261010.010.csv), [proto-call-bound-mask-placement-20261010.011.csv](proto-call-bound-mask-placement-20261010.011.csv), [proto-call-bound-mask-placement-20261010.012.csv](proto-call-bound-mask-placement-20261010.012.csv), [proto-call-bound-mask-placement-20261010.013.csv](proto-call-bound-mask-placement-20261010.013.csv), [proto-call-bound-mask-placement-20261010.014.csv](proto-call-bound-mask-placement-20261010.014.csv), [proto-call-bound-mask-placement-20261010.015.csv](proto-call-bound-mask-placement-20261010.015.csv), [proto-call-bound-mask-placement-20261010.016.csv](proto-call-bound-mask-placement-20261010.016.csv), [proto-call-bound-mask-placement-20261010.017.csv](proto-call-bound-mask-placement-20261010.017.csv), [proto-call-bound-mask-placement-20261010.018.csv](proto-call-bound-mask-placement-20261010.018.csv), [proto-call-bound-mask-placement-20261010.019.csv](proto-call-bound-mask-placement-20261010.019.csv), [proto-call-bound-mask-placement-20261010.020.csv](proto-call-bound-mask-placement-20261010.020.csv), [proto-call-bound-mask-placement-20261010.021.csv](proto-call-bound-mask-placement-20261010.021.csv), [proto-call-bound-mask-placement-20261010.022.csv](proto-call-bound-mask-placement-20261010.022.csv), [proto-call-bound-mask-placement-20261010.023.csv](proto-call-bound-mask-placement-20261010.023.csv), [proto-call-bound-mask-placement-20261010.024.csv](proto-call-bound-mask-placement-20261010.024.csv), [proto-call-bound-mask-placement-20261010.025.csv](proto-call-bound-mask-placement-20261010.025.csv), [proto-call-bound-mask-placement-20261010.026.csv](proto-call-bound-mask-placement-20261010.026.csv), [proto-call-bound-mask-placement-20261010.027.csv](proto-call-bound-mask-placement-20261010.027.csv), [proto-call-bound-mask-placement-20261010.028.csv](proto-call-bound-mask-placement-20261010.028.csv), [proto-call-bound-mask-placement-20261010.029.csv](proto-call-bound-mask-placement-20261010.029.csv), [proto-call-bound-mask-placement-20261010.030.csv](proto-call-bound-mask-placement-20261010.030.csv), [proto-call-bound-mask-placement-20261010.031.csv](proto-call-bound-mask-placement-20261010.031.csv), [proto-call-bound-mask-placement-20261010.032.csv](proto-call-bound-mask-placement-20261010.032.csv), [proto-call-bound-mask-placement-20261010.033.csv](proto-call-bound-mask-placement-20261010.033.csv), [proto-call-bound-mask-placement-20261010.034.csv](proto-call-bound-mask-placement-20261010.034.csv), [proto-call-bound-mask-placement-20261010.035.csv](proto-call-bound-mask-placement-20261010.035.csv), [proto-call-bound-mask-placement-20261010.036.csv](proto-call-bound-mask-placement-20261010.036.csv), [proto-call-bound-mask-placement-20261010.037.csv](proto-call-bound-mask-placement-20261010.037.csv), [proto-call-bound-mask-placement-20261010.038.csv](proto-call-bound-mask-placement-20261010.038.csv), [proto-call-bound-mask-placement-20261010.039.csv](proto-call-bound-mask-placement-20261010.039.csv).
