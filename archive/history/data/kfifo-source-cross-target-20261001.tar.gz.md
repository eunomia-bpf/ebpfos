# kfifo-source-cross-target-20261001.tar.gz

Recorded 2026-10-10 from `results/kfifo-source-cross-target-20261001.tar.gz`. Run date 2026-10-01 (name); workstream KFIFO; stored allocation 1,785,856 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-source-closure.md](../../../docs/history/toolchain-before-end-state/kfifo-source-closure.md):

> The same `run-kvm.sh` also emits an x86 object from the **same lowered LLVM
> IR** for `__kfifo_out_linear` and links it to a small static native oracle.
> The unchanged Kbuild IR calls `__x86_return_thunk`, so the oracle supplies a
> user-space return stub; it also drops unrelated export metadata before
> linking. In `results/kfifo-source-cross-target-20261001/`, both the native
> guest process and the BPF component program returned `(2, 2)` for a 2-byte
> limit and `(4, 2)` for a 10-byte limit on the same initial FIFO fields. The
> raw guest output, binaries, hashes, and compiler IR are retained. This is a
> two-case cross-target check of one source method. The x86 copy ran in guest
> **user space**, not as a live Linux kernel method, and the test does not
> establish full stateful-object takeover.

Recorded command/input/tool observations:

- `kfifo-source-cross-target-20261001/compiler/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-source-cross-target-20261001/compiler/sources/lib/kfifo/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERN

Observed results (source statements, including failed attempts):

- `kfifo-source-cross-target-20261001/compiler/__kfifo_out/codegen-llvm19.log`: error: kernel/lib/kfifo.c:144:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-source-cross-target-20261001/compiler/__kfifo_out/codegen-llvm19.log`: error: kernel/lib/kfifo.c:145:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-source-cross-target-20261001/summary.txt`: KFIFO_NATIVE_RESULT short=131074 long=262146
- `kfifo-source-cross-target-20261001/summary.txt`: KFIFO_RESULT init=0 short=131074 long=262146
- `kfifo-source-cross-target-20261001/summary.txt`: KFIFO_SOURCE_METHOD_PASS
- `kfifo-source-cross-target-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=8
- `kfifo-source-cross-target-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1
- `kfifo-source-cross-target-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=1

The extract contains 188 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 52 regular files and read 32 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [kfifo-source-cross-target-20261001.tar.gz.001.csv](kfifo-source-cross-target-20261001.tar.gz.001.csv).
