# kfifo-source-linear-final-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-source-linear-final-20261001.tar.gz`. Run date 2026-10-01 (name); lane KFIFO; stored allocation 1,290,240 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-source-closure.md](../../../docs/history/toolchain-before-end-state/kfifo-source-closure.md):

> The four-vCPU KVM run in `results/kfifo-source-linear-final-20261001/` loaded
> the linked object as a component program. With `in=6`, `out=2`, `mask=7`,
> the unchanged source method returned `(count=2, tail=2)` for a 2-byte limit
> and `(count=4, tail=2)` for a 10-byte limit. The guest reported
> `KFIFO_SOURCE_METHOD_PASS`; `console.log`, object and image hashes, compiler
> logs, and unchanged `.text` byte dumps are in the result.

Recorded command/input/tool observations:

- `kfifo-source-linear-final-20261001/compiler/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-source-linear-final-20261001/compiler/sources/lib/kfifo/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=implicit-int -Werror=retu

Observed results (source statements, including failed attempts):

- `kfifo-source-linear-final-20261001/compiler/__kfifo_out/codegen.log`: error: kernel/lib/kfifo.c:144:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-source-linear-final-20261001/compiler/__kfifo_out/codegen.log`: error: kernel/lib/kfifo.c:145:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-source-linear-final-20261001/compiler/__kfifo_in/codegen.log`: error: kernel/lib/kfifo.c:105:2: in function __kfifo_in i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-source-linear-final-20261001/compiler/__kfifo_in/codegen.log`: error: kernel/lib/kfifo.c:106:2: in function __kfifo_in i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-source-linear-final-20261001/summary.txt`: KFIFO_RESULT init=0 short=131074 long=262146
- `kfifo-source-linear-final-20261001/summary.txt`: KFIFO_SOURCE_METHOD_PASS
- `kfifo-source-linear-final-20261001/summary.txt`: qemu_status=1
- `kfifo-source-linear-final-20261001/console.log`: KFIFO_RESULT init=0 short=131074 long=262146
- `kfifo-source-linear-final-20261001/console.log`: KFIFO_SOURCE_METHOD_PASS
- `kfifo-source-linear-final-20261001/compiler-summary.txt`: source_ir=PASS
- `kfifo-source-linear-final-20261001/compiler/__kfifo_init/codegen.log`: error: invalid operand in inline asm: 'bsrq $1,${0:q}' at line 980890
- `kfifo-source-linear-final-20261001/compiler/__kfifo_init/codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-source-linear-final-20261001/compiler/frontend.log`: X86_IR_PASS lib/kfifo.c /workspaces/repository/results/kfifo-source-linear-final-20261001/compiler/sources/lib/kfifo/source.ll
- `kfifo-source-linear-final-20261001/compiler/identity.txt`: 04c7a7d2b289fb01050b6e330a11bf8ba9db5b6b2109495bb97c8f03efcdcab7  /workspaces/repository/tools/componentizer/plan/x86_ir_pass.cpp
- `kfifo-source-linear-final-20261001/compiler/identity.txt`: 174840fd8d128796ee1357845c85dd4994bfca2288abcb511611ebe4c08b0143  /workspaces/repository/results/kfifo-source-linear-final-20261001/compiler/x86-ir-pass.so

The extract contains 119 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 41 regular files and read 25 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- kfifo-source-linear-final-20261001/compiler/sources/lib/kfifo/forms.tsv: structured text exceeds the preview; full table extraction pending

CSV extracts: [kfifo-source-linear-final-20261001.tar.gz.key-001.csv](kfifo-source-linear-final-20261001.tar.gz.key-001.csv).
