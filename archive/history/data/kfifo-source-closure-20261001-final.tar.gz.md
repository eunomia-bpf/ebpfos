# kfifo-source-closure-20261001-final.tar.gz

Recorded 2026-10-10 from `results/kfifo-source-closure-20261001-final.tar.gz`. Run date 2026-10-01 (name); workstream KFIFO; stored allocation 1,064,960 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-source-closure.md](../../../docs/history/toolchain-before-end-state/kfifo-source-closure.md):

> On 2026-10-01, the unmodified source reached LLVM IR and all six selected
> closures passed the generic x86 lowering pass. BPF code generation then
> failed on `__kfifo_init` because `bsrq` inline assembly remained, and on
> `__kfifo_in` and `__kfifo_out` because their runtime-length `memcpy` calls
> were unsupported by the backend. Three smaller closures
> (`__kfifo_out_linear`, `__kfifo_skip_r`, and `__kfifo_len_r`) emitted BPF
> objects. Those objects retain unrelated `.export_symbol` records with
> unresolved references, and none is a loadable program entry; code generation
> is not verifier admission. This exposes two generic compiler tasks for
> stateful C: a semantic lowering for bit scans and a verifier-compatible
> bounded memory-copy lowering. Neither is solved by hand-writing kfifo
> methods or by increasing verifier budgets. The raw run is
> `results/kfifo-source-closure-20261001-final/` (untracked).

Recorded command/input/tool observations:

- `kfifo-source-closure-20261001-final/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-source-closure-20261001-final/sources/lib/kfifo/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --t

Observed results (source statements, including failed attempts):

- `kfifo-source-closure-20261001-final/__kfifo_out/codegen-llvm19.log`: error: kernel/lib/kfifo.c:144:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-source-closure-20261001-final/__kfifo_out/codegen-llvm19.log`: error: kernel/lib/kfifo.c:145:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-source-closure-20261001-final/summary.txt`: source_ir=PASS
- `kfifo-source-closure-20261001-final/summary.txt`: __kfifo_init lower_status=0
- `kfifo-source-closure-20261001-final/summary.txt`: __kfifo_init codegen_status=1
- `kfifo-source-closure-20261001-final.tar.gz:artifact-counts`: member_bytes=5287376
- `kfifo-source-closure-20261001-final.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=6
- `kfifo-source-closure-20261001-final.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The extract contains 108 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 40 regular files and read 27 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [kfifo-source-closure-20261001-final.tar.gz.001.csv](kfifo-source-closure-20261001-final.tar.gz.001.csv).
