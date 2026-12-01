# px3-message-publication-20261010-03

Recorded 2026-10-10 from `results/px3-message-publication-20261010-03`. Run date 2026-10-10 (name); workstream PX3; stored allocation 143,360 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/message-publication/README.md](../../../experiments/proto/archive/native-abi/message-publication/README.md):

> Passing separate guest consoles, verifier/kernel archives, compiler/IR/disassembly and summary;
> preliminary compiler control;
> passed native trials with shutdown-printk archive corruption.
> Final runner saves kernel logs/silences printk after measurements before export.
> Raw compressed; no canonical IR/BTF/image copies.
> Full record and kernel options.
> Compiler-selection lesson;
> x86-control lesson.
> Preservation audit.

Recorded command/input/tool observations:

- `px3-message-publication-20261010-03/build.log.gz`: 0.	Program arguments: clang-18 -O2 -g -target bpf -mcpu=v3 -I/usr/include/x86_64-linux-gnu -DBUILTIN -c /workspaces/repository/experiments/proto/archive/native-abi/message-publication/component.c -o /workspaces/repository/results/px3-message-publication-20261010-03/build-zqpu1pqk/builtin.o
- `px3-message-publication-20261010-03/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `px3-message-publication-20261010-03/build.log.gz`: 0.	Program arguments: clang-18 -O2 -g -target bpf -mcpu=v3 -I/usr/include/x86_64-linux-gnu -DSTORE_ONLY -c /workspaces/repository/experiments/proto/archive/native-abi/message-publication/component.c -o /workspaces/repository/results/px3-message-publication-20261010-03/build-zqpu1pqk/store.o

Observed results (source statements, including failed attempts):

- `px3-message-publication-20261010-03/build.log.gz`: fatal error: error in backend: Cannot select: 0x5f46e31a4220: i64,ch = AtomicLoad<(volatile dereferenceable load acquire (s64) from `ptr getelementptr inbounds (%struct.state, ptr @shared, i64 0, i32 1)`, align 64)> 0x5f46e311d760, 0x5f46e31a40d0, experiments/proto/archive/native-abi/message-publication/component.c:21:30
- `px3-message-publication-20261010-03/build.log.gz`: clang-18: error: clang frontend command failed with exit code 70 (use -v to see invocation)
- `px3-message-publication-20261010-03/build.log.gz`: 3.	Running pass 'Function Pass Manager' on module '/workspaces/repository/experiments/proto/archive/native-abi/message-publication/component.c'.
- `px3-message-publication-20261010-03/build.log.gz`: 4.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@component'
- `px3-message-publication-20261010-03/native/linux-summary.txt`: PX3_EXIT=0
- `px3-message-publication-20261010-03:artifact-counts`: regular_files=17
- `px3-message-publication-20261010-03:artifact-counts`: member_bytes=87249

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 17 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px3-message-publication-20261010-03.001.csv](px3-message-publication-20261010-03.001.csv).
