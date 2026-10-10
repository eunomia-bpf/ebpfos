# kfifo-memcpy-roundtrip-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-memcpy-roundtrip-20261001.tar.gz`. Run date 2026-10-01 (name); lane KFIFO; stored allocation 2,617,344 bytes.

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
- `kfifo-memcpy-roundtrip-20261001/compiler/compiler/sources/lib/kfifo/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=implicit-int -Werro

Observed results (source statements, including failed attempts):

- `kfifo-memcpy-roundtrip-20261001/compiler/__kfifo_out.original.log`: error: kernel/lib/kfifo.c:144:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-memcpy-roundtrip-20261001/compiler/__kfifo_out.original.log`: error: kernel/lib/kfifo.c:145:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-memcpy-roundtrip-20261001/compiler/__kfifo_in.original.log`: error: kernel/lib/kfifo.c:105:2: in function __kfifo_in i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-memcpy-roundtrip-20261001/compiler/__kfifo_in.original.log`: error: kernel/lib/kfifo.c:106:2: in function __kfifo_in i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-memcpy-roundtrip-20261001/summary.txt`: Booting from ROM...
- `kfifo-memcpy-roundtrip-20261001/summary.txt`: KFIFO_ROUNDTRIP_EXEC_PASS methods=2 cases=8
- `kfifo-memcpy-roundtrip-20261001/summary.txt`: qemu_status=1
- `kfifo-memcpy-roundtrip-20261001/summary.txt`: build_mode=llvm_inline
- `kfifo-memcpy-roundtrip-20261001/console.log`: KFIFO_ROUNDTRIP_EXEC_PASS methods=2 cases=8
- `kfifo-memcpy-roundtrip-20261001/compiler-summary.txt`: __kfifo_in original=1 expanded=0
- `kfifo-memcpy-roundtrip-20261001/compiler/compiler/__kfifo_init/codegen-llvm19.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-memcpy-roundtrip-20261001/compiler/compiler/__kfifo_init/codegen.log`: error: invalid operand in inline asm: 'bsrq $1,${0:q}' at line 980890
- `kfifo-memcpy-roundtrip-20261001/compiler/compiler/__kfifo_init/codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-memcpy-roundtrip-20261001/compiler/compiler/frontend.log`: X86_IR_PASS lib/kfifo.c /workspaces/repository/results/kfifo-memcpy-roundtrip-20261001/compiler/compiler/sources/lib/kfifo/source.ll
- `kfifo-memcpy-roundtrip-20261001/compiler/compiler/identity.txt`: 3659d9b1560cf04a1550fdd913085623a49d72151dc151fb9e966d3c2341da59  /workspaces/repository/tools/componentizer/plan/x86_ir_pass.cpp
- `kfifo-memcpy-roundtrip-20261001/compiler/compiler/identity.txt`: 109f0418e074eedbe6587315093b6bcff98f9e2de631e102817b27da91d1a953  /workspaces/repository/results/kfifo-memcpy-roundtrip-20261001/compiler/compiler/x86-ir-pass.so

The extract contains 175 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 73 regular files and read 39 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- kfifo-memcpy-roundtrip-20261001/compiler/compiler/sources/lib/kfifo/forms.tsv: structured text exceeds the preview; full table extraction pending

CSV extracts: [kfifo-memcpy-roundtrip-20261001.tar.gz.key-001.csv](kfifo-memcpy-roundtrip-20261001.tar.gz.key-001.csv).
