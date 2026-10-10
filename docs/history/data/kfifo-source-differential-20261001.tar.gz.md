# kfifo-source-differential-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-source-differential-20261001.tar.gz`. Run date 2026-10-01 (name); lane KFIFO; stored allocation 2,154,496 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-source-closure.md](../../../docs/history/toolchain-before-end-state/kfifo-source-closure.md):

> `differential_probe.bpf.c` and `differential_runner.c` extend this check to
> 512 deterministic valid FIFO states. The guest runner calls the x86 method
> and the loaded BPF component method for each state, then compares the count
> and tail. FIFO sizes range from 2 to 1024; the cases include empty and full
> states, variable read limits, and explicit unsigned counter wraparound.
> `results/kfifo-source-differential-20261001/console.log` records
> `KFIFO_DIFF_PASS cases=512 seed=0x6b666966` from a four-vCPU KVM run. Both
> copies still come from the same source closure, so agreement checks this
> compiler path across two targets; it does not independently prove the Linux
> method correct or solve pointer-bearing methods.

Recorded command/input/tool observations:

- `kfifo-source-differential-20261001/compiler/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-source-differential-20261001/compiler/sources/lib/kfifo/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=implicit-int -Werror=retu

Observed results (source statements, including failed attempts):

- `kfifo-source-differential-20261001/compiler/__kfifo_out/codegen-llvm19.log`: error: kernel/lib/kfifo.c:144:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-source-differential-20261001/compiler/__kfifo_out/codegen-llvm19.log`: error: kernel/lib/kfifo.c:145:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-source-differential-20261001/compiler/__kfifo_out/codegen.log`: error: kernel/lib/kfifo.c:144:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-source-differential-20261001/compiler/__kfifo_out/codegen.log`: error: kernel/lib/kfifo.c:145:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-source-differential-20261001/summary.txt`: Booting from ROM...
- `kfifo-source-differential-20261001/summary.txt`: KFIFO_NATIVE_RESULT short=131074 long=262146
- `kfifo-source-differential-20261001/summary.txt`: KFIFO_RESULT init=0 short=131074 long=262146
- `kfifo-source-differential-20261001/summary.txt`: KFIFO_SOURCE_METHOD_PASS
- `kfifo-source-differential-20261001/summary.txt`: KFIFO_DIFF_PASS cases=512 seed=0x6b666966
- `kfifo-source-differential-20261001/summary.txt`: qemu_status=1
- `kfifo-source-differential-20261001/compiler/__kfifo_init/codegen-llvm19.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-source-differential-20261001/compiler/__kfifo_init/codegen.log`: error: invalid operand in inline asm: 'bsrq $1,${0:q}' at line 980890
- `kfifo-source-differential-20261001/compiler/__kfifo_init/codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-source-differential-20261001/compiler/frontend.log`: X86_IR_PASS lib/kfifo.c /workspaces/repository/results/kfifo-source-differential-20261001/compiler/sources/lib/kfifo/source.ll
- `kfifo-source-differential-20261001/compiler/identity.txt`: d7f0eed7f8e1f8c2bca90470c507a865aa6b8e71c6ed3552e40010bdc6322b66  /workspaces/repository/tools/componentizer/plan/x86_ir_pass.cpp
- `kfifo-source-differential-20261001/compiler/identity.txt`: dedc016f3a2fd07aaa2c058b0de1f23a82313b38796179a088ed33e0b38f9d80  /workspaces/repository/results/kfifo-source-differential-20261001/compiler/x86-ir-pass.so

The extract contains 166 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 54 regular files and read 31 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- kfifo-source-differential-20261001/compiler/sources/lib/kfifo/forms.tsv: structured text exceeds the preview; full table extraction pending

CSV extracts: [kfifo-source-differential-20261001.tar.gz.key-001.csv](kfifo-source-differential-20261001.tar.gz.key-001.csv).
