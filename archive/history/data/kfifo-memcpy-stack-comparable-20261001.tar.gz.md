# kfifo-memcpy-stack-comparable-20261001.tar.gz

Recorded 2026-10-10 from `results/kfifo-memcpy-stack-comparable-20261001.tar.gz`. Run date 2026-10-01 (name); workstream KFIFO; stored allocation 1,859,584 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-postcodegen/COPY-LOWERING.md](../../../docs/history/toolchain-before-end-state/kfifo-postcodegen/COPY-LOWERING.md):

> On the **same kernel image** and source-derived method IR, the
> separate-call run in `results/kfifo-memcpy-stack-comparable-20261001/` again
> failed the stock verifier with `invalid unbounded variable-offset read from
> stack R7`. The inline run in `results/kfifo-memcpy-inline-20261001/` loaded
> and executed eight lengths (`0, 1, 2, 7, 15, 16, 17, 32`) in four-vCPU KVM,
> with expected byte sums and counts. This establishes one bounded stack-FIFO
> method case, not a persistent or automatically owned object. A global high
> inline threshold is only an experimental lever; a production algorithm
> would have to choose specialization sites from ownership and range facts
> and measure its code-size cost across many methods.

Recorded command/input/tool observations:

- `kfifo-memcpy-stack-comparable-20261001/compiler/tools.txt`: Ubuntu clang version 19.1.1 (1ubuntu1~24.04.2)
- `kfifo-memcpy-stack-comparable-20261001/compiler/compiler/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-memcpy-stack-comparable-20261001/compiler/compiler/sources/lib/kfifo/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_typ

Observed results (source statements, including failed attempts):

- `kfifo-memcpy-stack-comparable-20261001/compiler/__kfifo_out.original.log`: error: kernel/lib/kfifo.c:144:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-memcpy-stack-comparable-20261001/compiler/__kfifo_out.original.log`: error: kernel/lib/kfifo.c:145:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-memcpy-stack-comparable-20261001/summary.txt`: KFIFO_MEMCPY_STACK_LOAD_REJECT errno=13
- `kfifo-memcpy-stack-comparable-20261001/summary.txt`: qemu_status=1
- `kfifo-memcpy-stack-comparable-20261001/console.log`: invalid unbounded variable-offset read from stack R7
- `kfifo-memcpy-stack-comparable-20261001.tar.gz:artifact-counts`: member_bytes=7753930
- `kfifo-memcpy-stack-comparable-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=9
- `kfifo-memcpy-stack-comparable-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=2

The extract contains 193 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 63 regular files and read 39 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [kfifo-memcpy-stack-comparable-20261001.tar.gz.001.csv](kfifo-memcpy-stack-comparable-20261001.tar.gz.001.csv).
