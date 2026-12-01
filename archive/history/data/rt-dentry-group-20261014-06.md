# rt-dentry-group-20261014-06

Recorded 2026-10-10 from `results/rt-dentry-group-20261014-06`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt dentry group 20261014 06. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-dentry-group-20261014-06/manager-idioms.log.gz`: LLVM ERROR: Could not load library '/workspaces/repository/results/rt-dentry-group-20261014-06/work/compiler/loop-counts.so': /workspaces/repository/results/rt-dentry-group-20261014-06/work/compiler/loop-counts.so: invalid ELF header
- `rt-dentry-group-20261014-06/failure.log.gz`: RuntimeError: manager-idioms: LLVM ERROR: Could not load library '/workspaces/repository/results/rt-dentry-group-20261014-06/work/compiler/loop-counts.so': /workspaces/repository/results/rt-dentry-group-20261014-06/work/compiler/loop-counts.so: invalid ELF header
- `rt-dentry-group-20261014-06/compiler-record.json.gz`: compiler.loop-counts.so=7d18d4bce2c537e91e022a85fae8d8b6fd76d5192427747f830a951709b4ef32
- `rt-dentry-group-20261014-06/manager-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-06/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-06/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-06/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-06/work/compiler/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-dentry-group-20261014-06/work/manager.bc", "-o
- `rt-dentry-group-20261014-06/failure.log.gz`: target=work/(name+'-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(work/'compiler'/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],name+'-'+stage,env=env);current=target

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 154 regular files and read 46 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-dentry-group-20261014-06.001.csv](rt-dentry-group-20261014-06.001.csv).
