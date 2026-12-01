# p-native-strings-20261016

Recorded 2026-10-10 from `results/p-native-strings-20261016`. Run date 2026-10-16 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/string-contract-handoff.md](../../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/string-contract-handoff.md):

> Primary23ed25bcb,historical/producer raw `results/p-native-strings-20261016/`. This WK readback uses committed family/export/machine/control extracts,not a new raw KVM replay. Compressed source extracts,executed reader and counts remain under `results/wk-sched-compiler-refresh-20261016T211428Z/sched/string-handoff-readback/`;this analysis and three adjacent small CSVs cover the addition. No canonical IR/BTF/image copy,new build tree or WK compiler/KVM/link/timing call.

Recorded command/input/tool observations:

- `p-native-strings-20261016/fresh-target-override-refusals/fresh-before-4302-native-reconcile.log.gz`: 0.	Program arguments: opt-18 -mtriple=bpf -load-pass-plugin=/tmp/p-native-strings-20261016/final-types.so -passes=ebpfos-native-reconcile,verify /tmp/p-native-strings-20261016/fresh-before/4302/loop-checks.bc -o /tmp/p-native-strings-20261016/fresh-before/4302/native-reconcile.bc
- `p-native-strings-20261016/fresh-target-override-refusals/fresh-after-4301-native-boundary.log.gz`: 0.	Program arguments: opt-18 -mtriple=bpf -load-pass-plugin=/tmp/p-native-strings-20261016/final-types.so -passes=ebpfos-native-preparation,verify /tmp/p-native-strings-20261016/fresh-source/4298.bc -o /tmp/p-native-strings-20261016/fresh-after/4301/native-boundary.bc
- `p-native-strings-20261016/fresh-target-override-refusals/fresh-before-4305-native-reconcile.log.gz`: 0.	Program arguments: opt-18 -mtriple=bpf -load-pass-plugin=/tmp/p-native-strings-20261016/final-types.so -passes=ebpfos-native-reconcile,verify /tmp/p-native-strings-20261016/fresh-before/4305/loop-checks.bc -o /tmp/p-native-strings-20261016/fresh-before/4305/native-reconcile.bc

Observed results (source statements, including failed attempts):

- `p-native-strings-20261016/objtool.log.gz`: /workspaces/repository/.build/p-native-binding-bulk-20261014/string-contracts/vmlinux.o: warning: objtool: .eh_frame+0x4b44: data relocation to !ENDBR: bpf_selem_unlink_nofail+0x0
- `p-native-strings-20261016/objtool.log.gz`: /workspaces/repository/.build/p-native-binding-bulk-20261014/string-contracts/vmlinux.o: warning: objtool: .eh_frame+0xe1404: data relocation to !ENDBR: tty_ldisc_failto+0x0
- `p-native-strings-20261016/fresh-after-3852-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/wk-scheduler-cut-20261015T052501Z/wk-sched-compiler-refresh-20261016T221501Z/sched/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/wk-scheduler-cut-20261015T052501Z/wk-sched-compiler-refresh-20261016T221501Z/sched/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/tmp/p-native-strings-20261016/fresh-after/3852/idioms.bc", "-o", "/tmp/p-native-strings-20261016/fresh-after/3852/assembly.bc"], "rc": 0}
- `p-native-strings-20261016/fresh-after-4303-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/wk-scheduler-cut-20261015T052501Z/wk-sched-compiler-refresh-20261016T221501Z/sched/assembly.so", "-passes=p-x86-require-lowered,verify", "/tmp/p-native-strings-20261016/fresh-after/4303/types.bc", "-o", "/tmp/p-native-strings-20261016/fresh-after/4303/assembly-requirements.bc"], "rc": 0}
- `p-native-strings-20261016/fresh-before-4301-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/p-native-strings-20261016/final-types.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/wk-scheduler-cut-20261015T052501Z/wk-sched-compiler-refresh-20261016T221501Z/sched/abi.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/wk-scheduler-cut-20261015T052501Z/wk-sched-compiler-refresh-20261016T221501Z/sched/arg-packets.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/wk-scheduler-cut-20261015T052501Z/wk-sched-compiler-refresh-20261016T221501Z/sched/subprograms.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/w
- `p-native-strings-20261016/image-final/linux-final-link.log.gz`: Ignoring variable '__TRACE_SYSTEM____GFP_NOFAIL_BIT': DWARF has no matching ELF storage
- `p-native-strings-20261016/image-final/linux-final-link.log.gz`: Ignoring variable 'TRACE_SYSTEM____GFP_NOFAIL_BIT': DWARF has no matching ELF storage
- `p-native-strings-20261016/image-final/linux-zoffset-symbols.log.gz`: 0000000000341260 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,164 regular files and read 1,051 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-strings-20261016.001.csv](p-native-strings-20261016.001.csv), [p-native-strings-20261016.002.csv](p-native-strings-20261016.002.csv).
