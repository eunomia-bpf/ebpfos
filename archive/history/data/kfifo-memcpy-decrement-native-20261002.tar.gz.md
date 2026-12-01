# kfifo-memcpy-decrement-native-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 1 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive was already removed before this defect was found; no fresh reread is claimed. See [kfifo-memcpy-decrement-native-20261002.tar.gz.header-audit.csv](kfifo-memcpy-decrement-native-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/kfifo-memcpy-decrement-native-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 1,839,104 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-postcodegen/COPY-LOWERING.md](../../../docs/history/toolchain-before-end-state/kfifo-postcodegen/COPY-LOWERING.md):

> In `results/kfifo-memcpy-decrement-native-20261002/`, the unchanged x86
> `__kfifo_in/out` methods matched the decrement-expanded versions for 512
> deterministic cases per method in KVM. Both transformed methods emitted BPF
> objects. But the persistent-map load in
> `results/kfifo-memcpy-persistent-decrement-20261002/` was rejected by the
> stock verifier with `invalid variable-offset read from stack R6`; it stopped
> after 200 processed instructions, versus 777 for the index form's different
> stack-bound rejection. The kernel image hash was the same. Loop shape alone
> therefore did not establish the missing dynamic copy bound, and no
> persistent-map operation executed.

Recorded command/input/tool observations:

- `kfifo-memcpy-decrement-native-20261002/compiler/tools.txt`: Ubuntu clang version 19.1.1 (1ubuntu1~24.04.2)
- `kfifo-memcpy-decrement-native-20261002/compiler/compiler/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-memcpy-decrement-native-20261002/compiler/compiler/sources/lib/kfifo/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=implicit-int

Observed results (source statements, including failed attempts):

- `kfifo-memcpy-decrement-native-20261002/compiler/__kfifo_out.original.log`: error: kernel/lib/kfifo.c:144:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-memcpy-decrement-native-20261002/compiler/__kfifo_out.original.log`: error: kernel/lib/kfifo.c:145:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-memcpy-decrement-native-20261002/compiler/__kfifo_in.original.log`: error: kernel/lib/kfifo.c:105:2: in function __kfifo_in i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-memcpy-decrement-native-20261002/compiler/__kfifo_in.original.log`: error: kernel/lib/kfifo.c:106:2: in function __kfifo_in i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-memcpy-decrement-native-20261002/summary.txt`: Booting from ROM...
- `kfifo-memcpy-decrement-native-20261002/summary.txt`: KFIFO_MEMCPY_NATIVE_DIFF_PASS cases=512 methods=2 seed=0x6d656d63
- `kfifo-memcpy-decrement-native-20261002/summary.txt`: qemu_status=1
- `kfifo-memcpy-decrement-native-20261002/summary.txt`: copy_pass=expand-dynamic-memcpy-decrement
- `kfifo-memcpy-decrement-native-20261002/console.log`: KFIFO_MEMCPY_NATIVE_DIFF_PASS cases=512 methods=2 seed=0x6d656d63
- `kfifo-memcpy-decrement-native-20261002/compiler-summary.txt`: __kfifo_in original=1 expanded=0
- `kfifo-memcpy-decrement-native-20261002/compiler/compiler/__kfifo_init/codegen-llvm19.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-memcpy-decrement-native-20261002/compiler/compiler/__kfifo_init/codegen.log`: error: invalid operand in inline asm: 'bsrq $1,${0:q}' at line 980890
- `kfifo-memcpy-decrement-native-20261002/compiler/compiler/__kfifo_init/codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-memcpy-decrement-native-20261002/compiler/compiler/frontend.log`: X86_IR_PASS lib/kfifo.c /workspaces/repository/results/kfifo-memcpy-decrement-native-20261002/compiler/compiler/sources/lib/kfifo/source.ll
- `kfifo-memcpy-decrement-native-20261002/compiler/compiler/identity.txt`: ae1f7516e0c7a9d7b9dc46a1daeadeaae8c2f1f3433c467ec5ccb63ed4b2f799  /workspaces/repository/tools/componentizer/plan/x86_ir_pass.cpp
- `kfifo-memcpy-decrement-native-20261002/compiler/compiler/identity.txt`: cf8d334e3acaabd3b1cf9f4cd2dd1d51904d66f4eda387d4668ecf104e54995b  /workspaces/repository/results/kfifo-memcpy-decrement-native-20261002/compiler/compiler/x86-ir-pass.so

The extract contains 182 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 64 regular files and read 38 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-memcpy-decrement-native-20261002.tar.gz.key-001.csv](kfifo-memcpy-decrement-native-20261002.tar.gz.key-001.csv).
