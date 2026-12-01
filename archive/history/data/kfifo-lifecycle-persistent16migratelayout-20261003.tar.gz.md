# kfifo-lifecycle-persistent16migratelayout-20261003.tar.gz

Recorded 2026-10-10 from `results/kfifo-lifecycle-persistent16migratelayout-20261003.tar.gz`. Run date 2026-10-03 (name); workstream KFIFO; stored allocation 5,439,488 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/README.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/README.md):

> ```sh
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dynamic-<run> dynamic
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-fixed16-<run> fixed16
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch-<run> dispatch
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch32-<run> dispatch32
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch64-<run> dispatch64
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch128-<run> dispatch128
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch256-<run> dispatch256
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch256map-<run> dispatch256map
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch32mapmove-<run> dispatch32mapmove
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch64mapmove-<run> dispatch64mapmove
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch128mapmove-<run> dispatch128mapmove
> sh experiments [context excerpt ends]

Recorded command/input/tool observations:

- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/compiler/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/compiler/sources/lib/kfifo/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compi

Observed results (source statements, including failed attempts):

- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/original-llvm19-codegen.log`: error: invalid operand in inline asm: 'bsrq $1,${0:q}' at line 980890
- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/original-llvm19-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/summary.txt`: llvm18_original_status=1
- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/summary.txt`: llvm18_ctlz_status=134
- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/summary.txt`: llvm19_original_status=1
- `kfifo-lifecycle-persistent16migratelayout-20261003.tar.gz:artifact-counts`: member_bytes=27811459
- `kfifo-lifecycle-persistent16migratelayout-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=19
- `kfifo-lifecycle-persistent16migratelayout-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=3

The extract contains 401 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 137 regular files and read 77 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [kfifo-lifecycle-persistent16migratelayout-20261003.tar.gz.001.csv](kfifo-lifecycle-persistent16migratelayout-20261003.tar.gz.001.csv).
