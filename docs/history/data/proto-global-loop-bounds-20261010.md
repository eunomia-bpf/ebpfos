# proto-global-loop-bounds-20261010

Recorded 2026-10-10 from `results/proto-global-loop-bounds-20261010`. Run date 2026-10-10 (name); lane PROTO; stored allocation 8,990,720 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/global-loop-bounds/README.md](../../../experiments/proto/global-loop-bounds/README.md):

> Compressed raw (~8.3 MiB):
> exact sources, optimized IR, objects/symbols/disassembly, loader builds, both
> KVM serial/archive sets, original/statistics verifier logs, every native comparison,
> summaries. Canonical image/library read in place; no IR/BTF/image copy or batch.
> Full report/reproduction.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-global-loop-bounds-20261010/global_caller_constant-loader.txt.gz`: libbpf: prog 'entry': BPF program load failed: -ENOSPC
- `proto-global-loop-bounds-20261010/global_caller_constant-loader.txt.gz`: libbpf: prog 'entry': failed to load: -ENOSPC
- `proto-global-loop-bounds-20261010/static_caller_mask-loader.txt.gz`: result mode=1 load_rc=0 errno=22 comparisons=2048 translated_slots=19 jit_bytes=121
- `proto-global-loop-bounds-20261010/console-stats.txt.gz`: BPF program is too large. Processed 1000001 insn
- `proto-global-loop-bounds-20261010/console-stats.txt.gz`: stack depth 0+0
- `proto-global-loop-bounds-20261010/stats-only/global_caller_constant-verifier.txt.gz`: BPF program is too large. Processed 1000001 insn
- `proto-global-loop-bounds-20261010/stats-only/global_caller_constant-verifier.txt.gz`: stack depth 0+0
- `proto-global-loop-bounds-20261010/stats-only/global_caller_constant-verifier.txt.gz`: processed 1000001 insns (limit 1000000) max_states_per_insn 4 total_states 10003 peak_states 10003 mark_read 0

The extract contains 57,566 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 71 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [proto-global-loop-bounds-20261010.001.csv](proto-global-loop-bounds-20261010.001.csv), [proto-global-loop-bounds-20261010.002.csv](proto-global-loop-bounds-20261010.002.csv), [proto-global-loop-bounds-20261010.003.csv](proto-global-loop-bounds-20261010.003.csv), [proto-global-loop-bounds-20261010.004.csv](proto-global-loop-bounds-20261010.004.csv), [proto-global-loop-bounds-20261010.005.csv](proto-global-loop-bounds-20261010.005.csv), [proto-global-loop-bounds-20261010.006.csv](proto-global-loop-bounds-20261010.006.csv), [proto-global-loop-bounds-20261010.007.csv](proto-global-loop-bounds-20261010.007.csv).
