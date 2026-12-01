# rt-zone-entry-20261014-02

Recorded 2026-10-10 from `results/rt-zone-entry-20261014-02`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt zone entry 20261014 02. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-zone-entry-20261014-02/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `rt-zone-entry-20261014-02/compiled/zone-verifier.log.gz`: math between ptr_ pointer and register with unbounded min value is not allowed
- `rt-zone-entry-20261014-02/compiled/zone-load.log.gz`: libbpf: prog 'rt_zone': BPF program load failed: -EINVAL
- `rt-zone-entry-20261014-02/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-zone-entry-20261014-02/optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-02/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-02/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-02/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-02/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-02/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-02/work/compiler/loop-counts.so", "-p
- `rt-zone-entry-20261014-02/idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-02/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-02/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-zone-entry-20261014-02/work/compiler/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-zone-entry-20261014-02/work/linked.bc", "-o", "/worksp
- `rt-zone-entry-20261014-02/compiled/zone-load.log.gz`: libbpf: prog 'rt_zone': failed to load: -EINVAL
- `rt-zone-entry-20261014-02/compiled/zone-load.log.gz`: libbpf: failed to load object '/zone.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 90 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-zone-entry-20261014-02.001.csv](rt-zone-entry-20261014-02.001.csv).
