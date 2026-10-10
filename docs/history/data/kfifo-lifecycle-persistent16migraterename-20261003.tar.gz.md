# kfifo-lifecycle-persistent16migraterename-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-lifecycle-persistent16migraterename-20261003.tar.gz`. Run date 2026-10-03 (name); lane KFIFO; stored allocation 5,435,392 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/README.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/README.md):

> The `persistent16migraterename` variant renames and reorders the two
> counter fields in version two: old `in@0` maps to `produced@8`, and old
> `out@4` maps to `consumed@4`. Two explicit `--rename` inputs express those
> semantic correspondences; the generator derives all field sizes and
> offsets from each BPF object's DWARF. The generated JSON plan is in
> `results/kfifo-lifecycle-persistent16migraterename-20261003/`.
> The two-version KVM sequence passed with two loads, six calls and three
> map checks. Omitting the rename inputs failed plan generation with `old
> field has no destination: in -> in`, recorded in `missing-rename.log`.
> The earlier same-name automatic case also passed after this change at
> `results/kfifo-lifecycle-persistent16migrateauto-postrename-20261003/`.
> Field names are not proof of semantic equivalence; this experiment
> requires the rename meanings to be supplied, and still handles only the
> flat pointer-free value.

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

- `kfifo-lifecycle-persistent16migraterename-20261003/bsr/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-lifecycle-persistent16migraterename-20261003/bsr/compiler/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-lifecycle-persistent16migraterename-20261003/bsr/compiler/sources/lib/kfifo/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=impli
- `kfifo-lifecycle-persistent16migraterename-20261003/bsr/ctlz-codegen.log`: 0.	Program arguments: llc-18 -march=bpf -filetype=obj /workspaces/repository/results/kfifo-lifecycle-persistent16migratelayout-20261003/bsr/ctlz.ll -o /workspaces/repository/results/kfifo-lifecycle-persistent16migratelayout-20261003/bsr/ctlz.bpf.o
- `kfifo-lifecycle-persistent16migraterename-20261003/memcpy/tools.txt`: Ubuntu clang version 19.1.1 (1ubuntu1~24.04.2)
- `kfifo-lifecycle-persistent16migraterename-20261003/memcpy/compiler/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-lifecycle-persistent16migraterename-20261003/memcpy/compiler/sources/lib/kfifo/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=im

Observed results (source statements, including failed attempts):

- `kfifo-lifecycle-persistent16migraterename-20261003/bsr/original-llvm19-codegen.log`: error: invalid operand in inline asm: 'bsrq $1,${0:q}' at line 980890
- `kfifo-lifecycle-persistent16migraterename-20261003/bsr/original-llvm19-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-lifecycle-persistent16migraterename-20261003/bsr/compiler/__kfifo_out/codegen-llvm19.log`: error: kernel/lib/kfifo.c:144:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-lifecycle-persistent16migraterename-20261003/bsr/compiler/__kfifo_out/codegen-llvm19.log`: error: kernel/lib/kfifo.c:145:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-lifecycle-persistent16migraterename-20261003/bsr/summary.txt`: llvm18_original_status=1
- `kfifo-lifecycle-persistent16migraterename-20261003/bsr/summary.txt`: llvm18_ctlz_status=134
- `kfifo-lifecycle-persistent16migraterename-20261003/bsr/summary.txt`: llvm19_original_status=1
- `kfifo-lifecycle-persistent16migraterename-20261003/bsr/summary.txt`: llvm19_ctlz_status=0
- `kfifo-lifecycle-persistent16migraterename-20261003/memcpy/compiler/__kfifo_init/codegen-llvm19.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-lifecycle-persistent16migraterename-20261003/memcpy/compiler/__kfifo_init/codegen.log`: error: invalid operand in inline asm: 'bsrq $1,${0:q}' at line 980890
- `kfifo-lifecycle-persistent16migraterename-20261003/memcpy/compiler/__kfifo_init/codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-lifecycle-persistent16migraterename-20261003/memcpy/compiler/frontend.log`: X86_IR_PASS lib/kfifo.c /workspaces/repository/results/kfifo-lifecycle-persistent16migratelayout-20261003/memcpy/compiler/sources/lib/kfifo/source.ll
- `kfifo-lifecycle-persistent16migraterename-20261003/memcpy/compiler/identity.txt`: 442804991b294dd8c4eca7213bf913cd07a1492de08da6d2629000adcb42b85f  /workspaces/repository/tools/componentizer/plan/x86_ir_pass.cpp
- `kfifo-lifecycle-persistent16migraterename-20261003/memcpy/compiler/identity.txt`: 84ab701e767225ae1261d9c9e74f14d2daff8f063343ff7342ae5350e511c067  /workspaces/repository/results/kfifo-lifecycle-persistent16migratelayout-20261003/memcpy/compiler/x86-ir-pass.so

The extract contains 420 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 142 regular files and read 80 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- kfifo-lifecycle-persistent16migraterename-20261003/bsr/compiler/sources/lib/kfifo/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- kfifo-lifecycle-persistent16migraterename-20261003/memcpy/compiler/sources/lib/kfifo/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [kfifo-lifecycle-persistent16migraterename-20261003.tar.gz.key-001.csv](kfifo-lifecycle-persistent16migraterename-20261003.tar.gz.key-001.csv).
