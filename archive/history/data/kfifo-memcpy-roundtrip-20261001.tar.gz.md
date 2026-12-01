# kfifo-memcpy-roundtrip-20261001.tar.gz

Recorded 2026-10-10 from `results/kfifo-memcpy-roundtrip-20261001.tar.gz`. Run date 2026-10-01 (name); workstream KFIFO; stored allocation 2,617,344 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-postcodegen/COPY-LOWERING.md](../../../docs/history/toolchain-before-end-state/kfifo-postcodegen/COPY-LOWERING.md):

> `results/kfifo-memcpy-roundtrip-20261001/` records
> `KFIFO_ROUNDTRIP_EXEC_PASS methods=2 cases=8` in four-vCPU KVM. The guest
> runner was linked from the loader source at commit `59f89c7`, copied only
> into the untracked result directory, because the shared checkout's loader
> files were being changed concurrently. The copied sources and their hashes
> are in the result. This is a two-method, one-entry, **stack-local** FIFO;
> it does not persist state across calls, migrate a live FIFO, or establish
> complete object ownership. Arena compat isolation is not involved.

Recorded command/input/tool observations:

- `kfifo-memcpy-roundtrip-20261001/compiler/tools.txt`: Ubuntu clang version 19.1.1 (1ubuntu1~24.04.2)
- `kfifo-memcpy-roundtrip-20261001/compiler/compiler/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-memcpy-roundtrip-20261001/compiler/compiler/sources/lib/kfifo/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D

Observed results (source statements, including failed attempts):

- `kfifo-memcpy-roundtrip-20261001/compiler/__kfifo_out.original.log`: error: kernel/lib/kfifo.c:144:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-memcpy-roundtrip-20261001/compiler/__kfifo_out.original.log`: error: kernel/lib/kfifo.c:145:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-memcpy-roundtrip-20261001/summary.txt`: Booting from ROM...KFIFO_ROUNDTRIP_EXEC_PASS methods=2 cases=8
- `kfifo-memcpy-roundtrip-20261001/summary.txt`: qemu_status=1
- `kfifo-memcpy-roundtrip-20261001/summary.txt`: build_mode=llvm_inline
- `kfifo-memcpy-roundtrip-20261001.tar.gz:artifact-counts`: member_bytes=12038710
- `kfifo-memcpy-roundtrip-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=10
- `kfifo-memcpy-roundtrip-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=2

The extract contains 206 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 73 regular files and read 40 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [kfifo-memcpy-roundtrip-20261001.tar.gz.001.csv](kfifo-memcpy-roundtrip-20261001.tar.gz.001.csv).
