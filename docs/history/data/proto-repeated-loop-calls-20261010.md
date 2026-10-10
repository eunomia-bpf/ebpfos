# proto-repeated-loop-calls-20261010

Recorded 2026-10-10 from `results/proto-repeated-loop-calls-20261010`. Run date 2026-10-10 (name); lane PROTO; stored allocation 3,284,992 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/repeated-loop-calls/README.md](../../../experiments/proto/repeated-loop-calls/README.md):

> Compressed raw (~2.9 MiB):
> exact executed sources/runner, optimized IR, objects/symbols/disassembly, caller
> byte comparisons, loader builds, KVM serial/archive, complete verifier logs,
> every native comparison/summary. Canonical image/library read in place;
> no IR/BTF/image copy or whole-image batch.
> Full report/reproduction.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-repeated-loop-calls-20261010/global_32-verifier.txt.gz`: processed 517 insns (limit 1000000) max_states_per_insn 3 total_states 22 peak_states 22 mark_read 0
- `proto-repeated-loop-calls-20261010/static_2-verifier.txt.gz`: processed 676 insns (limit 1000000) max_states_per_insn 3 total_states 13 peak_states 13 mark_read 0
- `proto-repeated-loop-calls-20261010/static_8-verifier.txt.gz`: processed 2684 insns (limit 1000000) max_states_per_insn 4 total_states 54 peak_states 54 mark_read 0
- `proto-repeated-loop-calls-20261010/global_1-loader.txt.gz`: result mode=1 load_rc=0 errno=22 comparisons=2048 translated_slots=19 jit_bytes=121
- `proto-repeated-loop-calls-20261010/static_128-verifier.txt.gz`: processed 42804 insns (limit 1000000) max_states_per_insn 4 total_states 854 peak_states 854 mark_read 0
- `proto-repeated-loop-calls-20261010/global_2-verifier.txt.gz`: processed 337 insns (limit 1000000) max_states_per_insn 3 total_states 7 peak_states 7 mark_read 0

The extract contains 143,610 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 91 regular files and read 22 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [proto-repeated-loop-calls-20261010.001.csv](proto-repeated-loop-calls-20261010.001.csv), [proto-repeated-loop-calls-20261010.002.csv](proto-repeated-loop-calls-20261010.002.csv), [proto-repeated-loop-calls-20261010.003.csv](proto-repeated-loop-calls-20261010.003.csv), [proto-repeated-loop-calls-20261010.004.csv](proto-repeated-loop-calls-20261010.004.csv), [proto-repeated-loop-calls-20261010.005.csv](proto-repeated-loop-calls-20261010.005.csv), [proto-repeated-loop-calls-20261010.006.csv](proto-repeated-loop-calls-20261010.006.csv), [proto-repeated-loop-calls-20261010.007.csv](proto-repeated-loop-calls-20261010.007.csv), [proto-repeated-loop-calls-20261010.008.csv](proto-repeated-loop-calls-20261010.008.csv), [proto-repeated-loop-calls-20261010.009.csv](proto-repeated-loop-calls-20261010.009.csv), [proto-repeated-loop-calls-20261010.010.csv](proto-repeated-loop-calls-20261010.010.csv), [proto-repeated-loop-calls-20261010.011.csv](proto-repeated-loop-calls-20261010.011.csv), [proto-repeated-loop-calls-20261010.012.csv](proto-repeated-loop-calls-20261010.012.csv), [proto-repeated-loop-calls-20261010.013.csv](proto-repeated-loop-calls-20261010.013.csv), [proto-repeated-loop-calls-20261010.014.csv](proto-repeated-loop-calls-20261010.014.csv), [proto-repeated-loop-calls-20261010.015.csv](proto-repeated-loop-calls-20261010.015.csv), [proto-repeated-loop-calls-20261010.016.csv](proto-repeated-loop-calls-20261010.016.csv).
