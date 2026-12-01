# rt-loadavg-layout-20261014-01

Recorded 2026-10-10 from `results/rt-loadavg-layout-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt loadavg layout 20261014 01. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-loadavg-layout-20261014-01/open-selection.json.gz`: [0].failed_subprogram=null
- `rt-loadavg-layout-20261014-01/open-selection.json.gz`: [1].failed_subprogram=null
- `rt-loadavg-layout-20261014-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-layout-20261014-01/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-layout-20261014-01/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-layout-20261014-01/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-layout-20261014-01/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-layout-20261014-01/work/runtime-compiler/identities.so", "-load-pass-plugin=/workspaces/reposi
- `rt-loadavg-layout-20261014-01/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-loadavg-layout-20261014-01/manager-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-layout-20261014-01/work/runtime-compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-loadavg-layout-20261014-01/work/manager-optimize.bc", "-o", "/workspaces/repository/results/rt-loadavg-layout-20261014-01/work/manager-memory-lowering.bc"], "rc": 0}
- `rt-loadavg-layout-20261014-01/runtime-compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-loadavg-layout-20261014-01/manager-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-layout-20261014-01/work/runtime-compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-layout-20261014-01/work/runtime-compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-loadavg-layout-20261014-01/work/manager-idioms.bc", "-o", "/workspaces/repository/results/rt-loadavg-layout-20261014-01/work/manager-assembly.bc"], "rc": 0}
- `rt-loadavg-layout-20261014-01/manager-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-layout-20261014-01/work/runtime-compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-layout-20261014-01/work/runtime-compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-layout-20261014-01/work/runtime-compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-layout-20261014-01/work/runtime-compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-layout-20261014-01/work/runtime-compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 242 regular files and read 70 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-loadavg-layout-20261014-01.001.csv](rt-loadavg-layout-20261014-01.001.csv).
