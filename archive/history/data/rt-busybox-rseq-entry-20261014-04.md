# rt-busybox-rseq-entry-20261014-04

Recorded 2026-10-10 from `results/rt-busybox-rseq-entry-20261014-04`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt busybox rseq entry 20261014 04. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-busybox-rseq-entry-20261014-04/failure.log.gz`: RuntimeError: lowered-source-imports: incompatible logical source prototype: __x64_sys_rseq physical=0 discarded=0 registers=1 complete=1 source=1
- `rt-busybox-rseq-entry-20261014-04/entry-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-busy
- `rt-busybox-rseq-entry-20261014-04/entry-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/entry-optimize.bc", "-o", "/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/entry-memory-lowering.bc"], "rc": 0}
- `rt-busybox-rseq-entry-20261014-04/provider-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/compiler/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-busybox-rseq-entry-202
- `rt-busybox-rseq-entry-20261014-04/provider-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-busy
- `rt-busybox-rseq-entry-20261014-04/provider-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/provider-optimize.bc", "-o", "/workspaces/repository/results/rt-busybox-rseq-entry-20261014-04/work/provider-memory-lowering.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 44 regular files and read 32 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-busybox-rseq-entry-20261014-04.001.csv](rt-busybox-rseq-entry-20261014-04.001.csv).
