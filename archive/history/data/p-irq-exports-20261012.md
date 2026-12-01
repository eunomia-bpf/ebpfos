# p-irq-exports-20261012

Recorded 2026-10-10 from `results/p-irq-exports-20261012`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p irq exports 20261012. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-irq-exports-20261012/compiler-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `p-irq-exports-20261012/admission-missing-irq-restore-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #12 SMP PREEMPT Mon Oct 12 02:54:48 UTC 2026
- `p-irq-exports-20261012/native-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #14 SMP PREEMPT Mon Oct 12 03:37:13 UTC 2026

Observed results (source statements, including failed attempts):

- `p-irq-exports-20261012/admission-missing-irq-restore-execution.log`: libbpf: prog 'write_closure_driver': BPF program load failed: -EINVAL
- `p-irq-exports-20261012/admission-missing-irq-restore-execution.log`: libbpf: prog 'write_closure_driver': failed to load: -EINVAL
- `p-irq-exports-20261012/admission-missing-irq-restore-execution.log`: libbpf: failed to load object '/closure.o'
- `p-irq-exports-20261012/native-kernel-build.log`: 168 | # define __aIn file included from c/workspaces/repository/.build/p-user-window-20261011/source/arch/x86/boot/compressed/error.cq:u7:
- `p-irq-exports-20261012/native-kernel-build.log`: /workspaces/repository/.build/p-user-window-20261011/source/include/linux/cleanup.h:500:42: In file included from note: /workspaces/repository/.build/p-user-window-20261011/source/arch/x86/boot/compressed/error.c:expanded from macro '\
- `p-irq-exports-20261012/native-kernel-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#13)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 58 regular files and read 40 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-irq-exports-20261012.001.csv](p-irq-exports-20261012.001.csv).
