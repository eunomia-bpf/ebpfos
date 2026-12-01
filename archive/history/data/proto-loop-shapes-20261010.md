# proto-loop-shapes-20261010

Recorded 2026-10-10 from `results/proto-loop-shapes-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 1,110,016 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/loops/loop-shapes/README.md](../../../experiments/proto/archive/loops/loop-shapes/README.md):

> Raw shapes, compressed KVM logs and timing samples.
> Full record and command.
> Loop proof-work lesson.
> Preservation evidence.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-loop-shapes-20261010/chunk-64/timing.txt.gz`: chunk=64 reentries=64 total_cycles=43529 cycles_per_step=10.6272 cycles_minus_syscalls_per_step=4.2983 ticks_per_step=4.7158 result=match
- `proto-loop-shapes-20261010/chunk-4096/timing.txt.gz`: chunk=4096 reentries=1 total_cycles=31958 cycles_per_step=7.8022 cycles_minus_syscalls_per_step=4.1836 ticks_per_step=2.8467 result=match
- `proto-loop-shapes-20261010/chunk-1/timing.txt.gz`: chunk=1 reentries=4096 total_cycles=991609 cycles_per_step=242.0920 cycles_minus_syscalls_per_step=58.6995 ticks_per_step=163.4746 result=match
- `proto-loop-shapes-20261010/chunk-256/timing.txt.gz`: chunk=256 reentries=16 total_cycles=36446 cycles_per_step=8.8979 cycles_minus_syscalls_per_step=4.1902 ticks_per_step=3.4858 result=match
- `proto-loop-shapes-20261010:artifact-counts`: regular_files=49
- `proto-loop-shapes-20261010:artifact-counts`: member_bytes=880882

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 49 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [proto-loop-shapes-20261010.001.csv](proto-loop-shapes-20261010.001.csv).
