# kfifo-lifecycle-persistent16migratelayout-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-lifecycle-persistent16migratelayout-20261003.tar.gz`. Run date 2026-10-03 (name); lane KFIFO; stored allocation 5,439,488 bytes.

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
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch256mapmove-<run> dispatch256mapmove
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch128mapshared-<run> dispatch128mapshared
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch128maploop-<run> dispatch128maploop
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16-<run> persistent16
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16full-<run> persistent16full
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16fulldec-<run> persistent16fulldec
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16unit-<run> persistent16unit
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16split-<run> persistent16split
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16reload-<run> persistent16reload
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16migrate-<run> persistent16migrate
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16migratev2-<run> persistent16migratev2
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16migratelayout-<run> persistent16migratelayout
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16migratequeue-<run> persistent16migratequeue results/kfifo-lifecycle-persistent16migratelayout-20261003
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16migrateauto-<run> persistent16migrateauto results/kfifo-lifecycle-persistent16migratelayout-20261003
> sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86 [context excerpt ends]

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md):

> ```sh
> sh experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-data-<run> results/kfifo-lifecycle-persistent16migratelayout-20261003 data
> sh experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-source-<run> results/kfifo-lifecycle-persistent16migratelayout-20261003 source
> sh experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-data-<run> results/kfifo-lifecycle-persistent16migratelayout-20261003 data x86
> sh experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-v2-data-<run> results/kfifo-lifecycle-persistent16migratelayout-20261003 data x86 v2
> sh experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-v3-correct-<run> results/kfifo-lifecycle-persistent16migraterename-20261003 data x86 v3 correct
> sh experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-v3-swapped-<run> results/kfifo-lifecycle-persistent16migraterename-20261003 data x86 v3 swapped
> sh experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-v3-multi-<run> results/kfifo-lifecycle-persistent16migraterename-20261003 data x86 v3 correct multi
> sh experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-v3-alias-<run> results/kfifo-lifecycle-persistent16migraterename-20261003 data x86 v3 correct alias
> sh experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-v4-short-<run> results/kfifo-lifecycle-persistent16migraterename-20261003 data x86 v4 correct single
> sh experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-v3-capacity-<run> results/kfifo-lifecycle-persistent16migraterename-20261003 data x86 v3 correct single checked
> sh experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-v5-wide-<run> results/kfifo-lifecycle-persistent16migraterename-20261003 data x86 v5 correct single checked32
> sh experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-v6-wide-short-<run> results/kfifo-lifecycle-persistent16migraterename-20261003 data x86 v6 correct single checked
> ```

Recorded command/input/tool observations:

- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/compiler/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/compiler/sources/lib/kfifo/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=impli
- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/ctlz-codegen.log`: 0.	Program arguments: llc-18 -march=bpf -filetype=obj /workspaces/repository/results/kfifo-lifecycle-persistent16migratelayout-20261003/bsr/ctlz.ll -o /workspaces/repository/results/kfifo-lifecycle-persistent16migratelayout-20261003/bsr/ctlz.bpf.o
- `kfifo-lifecycle-persistent16migratelayout-20261003/memcpy/tools.txt`: Ubuntu clang version 19.1.1 (1ubuntu1~24.04.2)
- `kfifo-lifecycle-persistent16migratelayout-20261003/memcpy/compiler/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-lifecycle-persistent16migratelayout-20261003/memcpy/compiler/sources/lib/kfifo/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=im

Observed results (source statements, including failed attempts):

- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/original-llvm19-codegen.log`: error: invalid operand in inline asm: 'bsrq $1,${0:q}' at line 980890
- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/original-llvm19-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/compiler/__kfifo_out/codegen-llvm19.log`: error: kernel/lib/kfifo.c:144:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/compiler/__kfifo_out/codegen-llvm19.log`: error: kernel/lib/kfifo.c:145:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/summary.txt`: llvm18_original_status=1
- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/summary.txt`: llvm18_ctlz_status=134
- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/summary.txt`: llvm19_original_status=1
- `kfifo-lifecycle-persistent16migratelayout-20261003/bsr/summary.txt`: llvm19_ctlz_status=0
- `kfifo-lifecycle-persistent16migratelayout-20261003/memcpy/compiler/__kfifo_init/codegen-llvm19.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-lifecycle-persistent16migratelayout-20261003/memcpy/compiler/__kfifo_init/codegen.log`: error: invalid operand in inline asm: 'bsrq $1,${0:q}' at line 980890
- `kfifo-lifecycle-persistent16migratelayout-20261003/memcpy/compiler/__kfifo_init/codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-lifecycle-persistent16migratelayout-20261003/memcpy/compiler/frontend.log`: X86_IR_PASS lib/kfifo.c /workspaces/repository/results/kfifo-lifecycle-persistent16migratelayout-20261003/memcpy/compiler/sources/lib/kfifo/source.ll
- `kfifo-lifecycle-persistent16migratelayout-20261003/memcpy/compiler/identity.txt`: 442804991b294dd8c4eca7213bf913cd07a1492de08da6d2629000adcb42b85f  /workspaces/repository/tools/componentizer/plan/x86_ir_pass.cpp
- `kfifo-lifecycle-persistent16migratelayout-20261003/memcpy/compiler/identity.txt`: 84ab701e767225ae1261d9c9e74f14d2daff8f063343ff7342ae5350e511c067  /workspaces/repository/results/kfifo-lifecycle-persistent16migratelayout-20261003/memcpy/compiler/x86-ir-pass.so

The extract contains 374 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 137 regular files and read 76 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- kfifo-lifecycle-persistent16migratelayout-20261003/bsr/compiler/sources/lib/kfifo/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- kfifo-lifecycle-persistent16migratelayout-20261003/memcpy/compiler/sources/lib/kfifo/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [kfifo-lifecycle-persistent16migratelayout-20261003.tar.gz.key-001.csv](kfifo-lifecycle-persistent16migratelayout-20261003.tar.gz.key-001.csv).
