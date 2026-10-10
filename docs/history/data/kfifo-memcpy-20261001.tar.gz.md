# kfifo-memcpy-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-memcpy-20261001.tar.gz`. Run date 2026-10-01 (name); lane KFIFO; stored allocation 1,486,848 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-postcodegen/COPY-LOWERING.md](../../../docs/history/toolchain-before-end-state/kfifo-postcodegen/COPY-LOWERING.md):

> On 2026-10-01, `results/kfifo-memcpy-20261001/` recorded LLVM 19.1.1
> rejecting the original `__kfifo_in` and `__kfifo_out` IR at dynamic
> `memcpy`. The same backend emitted BPF objects for both after the generic
> pass. The IR and objects retain unrelated Linux export metadata; neither
> object is a standalone loadable program, and no verifier result is claimed.

From [docs/lessons/memory-loop-idiom-reformation.md](../../../docs/lessons/memory-loop-idiom-reformation.md):

> The complete copy-lowering record reports 2026-10-01 LLVM 19.1.1 rejecting dynamic memcpy in unchanged `__kfifo_in/out`; generic expansion emitted objects. Inlining and O2 reintroduced memcpy, so the diagnostic reapplied expansion after optimization. The lifecycle record reports the 256-byte map carrier reconstructing eight memmove calls; disabling loop idioms did not remove them in that diagnostic. An overlap-aware forward/backward lowering matched 4,352 native cases and 4,352 KVM map-copy cases on 2026-10-02. Larger lifecycle objects then hit the stock processed-instruction limit. Raw: `results/kfifo-memcpy-20261001/`, `results/kfifo-lifecycle-dispatch256map-20261002/`, `results/kfifo-memmove-{semantics,overlap-local}-20261002/`.

Recorded command/input/tool observations:

- `kfifo-memcpy-20261001/tools.txt`: Ubuntu clang version 19.1.1 (1ubuntu1~24.04.2)
- `kfifo-memcpy-20261001/compiler/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-memcpy-20261001/compiler/sources/lib/kfifo/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=implicit-int -Werror=return-type -Werr

Observed results (source statements, including failed attempts):

- `kfifo-memcpy-20261001/__kfifo_out.original.log`: error: kernel/lib/kfifo.c:144:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-memcpy-20261001/__kfifo_out.original.log`: error: kernel/lib/kfifo.c:145:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-memcpy-20261001/__kfifo_in.original.log`: error: kernel/lib/kfifo.c:105:2: in function __kfifo_in i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-memcpy-20261001/__kfifo_in.original.log`: error: kernel/lib/kfifo.c:106:2: in function __kfifo_in i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-memcpy-20261001/summary.txt`: __kfifo_in original=1 expanded=0
- `kfifo-memcpy-20261001/summary.txt`: __kfifo_out original=1 expanded=0
- `kfifo-memcpy-20261001/compiler/__kfifo_init/codegen-llvm19.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-memcpy-20261001/compiler/__kfifo_init/codegen.log`: error: invalid operand in inline asm: 'bsrq $1,${0:q}' at line 980890
- `kfifo-memcpy-20261001/compiler/__kfifo_init/codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-memcpy-20261001/compiler/frontend.log`: X86_IR_PASS lib/kfifo.c /workspaces/repository/results/kfifo-memcpy-20261001/compiler/sources/lib/kfifo/source.ll
- `kfifo-memcpy-20261001/compiler/identity.txt`: d7f0eed7f8e1f8c2bca90470c507a865aa6b8e71c6ed3552e40010bdc6322b66  /workspaces/repository/tools/componentizer/plan/x86_ir_pass.cpp
- `kfifo-memcpy-20261001/compiler/identity.txt`: dedc016f3a2fd07aaa2c058b0de1f23a82313b38796179a088ed33e0b38f9d80  /workspaces/repository/results/kfifo-memcpy-20261001/compiler/x86-ir-pass.so

The extract contains 144 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 55 regular files and read 34 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- kfifo-memcpy-20261001/compiler/sources/lib/kfifo/forms.tsv: structured text exceeds the preview; full table extraction pending

CSV extracts: [kfifo-memcpy-20261001.tar.gz.key-001.csv](kfifo-memcpy-20261001.tar.gz.key-001.csv).
