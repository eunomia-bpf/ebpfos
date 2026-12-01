# kfifo-lifecycle-dispatch256map-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 2 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive was already removed before this defect was found; no fresh reread is claimed. See [kfifo-lifecycle-dispatch256map-20261002.tar.gz.header-audit.csv](kfifo-lifecycle-dispatch256map-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/kfifo-lifecycle-dispatch256map-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 4,636,672 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/README.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/README.md):

> An independent 256-byte carrier probe places the three byte buffers in one
> 768-byte ARRAY map value and keeps the FIFO descriptor local to the call.
> This changes only the data carrier; the same three source-derived methods
> and finite dispatch remain. LLVM 19.1.1 turns eight of the expanded byte
> copy loops back into `llvm.memmove` calls during optimization, then the BPF
> backend rejects the unsupported built-in before verifier load. The raw IR
> and codegen error are in
> `results/kfifo-lifecycle-dispatch256map-20261002/`, with `kvm_executed=no`.
> Disabling LLVM's memcpy and memmove loop idioms did not remove these calls
> in a separate diagnostic IR run. This ARRAY map provides a larger buffer,
> not component isolation or verification; no persistent ownership claim is
> established by this negative result.

From [docs/lessons/memory-loop-idiom-reformation.md](../../../docs/lessons/memory-loop-idiom-reformation.md):

> The complete copy-lowering record reports 2026-10-01 LLVM 19.1.1 rejecting dynamic memcpy in unchanged `__kfifo_in/out`; generic expansion emitted objects. Inlining and O2 reintroduced memcpy, so the diagnostic reapplied expansion after optimization. The lifecycle record reports the 256-byte map carrier reconstructing eight memmove calls; disabling loop idioms did not remove them in that diagnostic. An overlap-aware forward/backward lowering matched 4,352 native cases and 4,352 KVM map-copy cases on 2026-10-02. Larger lifecycle objects then hit the stock processed-instruction limit. Raw: `results/kfifo-memcpy-20261001/`, `results/kfifo-lifecycle-dispatch256map-20261002/`, `results/kfifo-memmove-{semantics,overlap-local}-20261002/`.

Recorded command/input/tool observations:

- `kfifo-lifecycle-dispatch256map-20261002/bsr/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-lifecycle-dispatch256map-20261002/bsr/compiler/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-lifecycle-dispatch256map-20261002/bsr/compiler/sources/lib/kfifo/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=implicit-int -We
- `kfifo-lifecycle-dispatch256map-20261002/bsr/ctlz-codegen.log`: 0.	Program arguments: llc-18 -march=bpf -filetype=obj /workspaces/repository/results/kfifo-lifecycle-dispatch256map-20261002/bsr/ctlz.ll -o /workspaces/repository/results/kfifo-lifecycle-dispatch256map-20261002/bsr/ctlz.bpf.o
- `kfifo-lifecycle-dispatch256map-20261002/memcpy/tools.txt`: Ubuntu clang version 19.1.1 (1ubuntu1~24.04.2)
- `kfifo-lifecycle-dispatch256map-20261002/memcpy/compiler/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-lifecycle-dispatch256map-20261002/memcpy/compiler/sources/lib/kfifo/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=implicit-int

Observed results (source statements, including failed attempts):

- `kfifo-lifecycle-dispatch256map-20261002/bsr/original-llvm19-codegen.log`: error: invalid operand in inline asm: 'bsrq $1,${0:q}' at line 980890
- `kfifo-lifecycle-dispatch256map-20261002/bsr/original-llvm19-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-lifecycle-dispatch256map-20261002/bsr/compiler/__kfifo_out/codegen-llvm19.log`: error: kernel/lib/kfifo.c:144:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-lifecycle-dispatch256map-20261002/bsr/compiler/__kfifo_out/codegen-llvm19.log`: error: kernel/lib/kfifo.c:145:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-lifecycle-dispatch256map-20261002/bsr/summary.txt`: llvm18_original_status=1
- `kfifo-lifecycle-dispatch256map-20261002/bsr/summary.txt`: llvm18_ctlz_status=134
- `kfifo-lifecycle-dispatch256map-20261002/bsr/summary.txt`: llvm19_original_status=1
- `kfifo-lifecycle-dispatch256map-20261002/bsr/summary.txt`: llvm19_ctlz_status=0
- `kfifo-lifecycle-dispatch256map-20261002/memcpy/compiler/__kfifo_init/codegen-llvm19.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-lifecycle-dispatch256map-20261002/memcpy/compiler/__kfifo_init/codegen.log`: error: invalid operand in inline asm: 'bsrq $1,${0:q}' at line 980890
- `kfifo-lifecycle-dispatch256map-20261002/memcpy/compiler/__kfifo_init/codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-lifecycle-dispatch256map-20261002/memcpy/compiler/frontend.log`: X86_IR_PASS lib/kfifo.c /workspaces/repository/results/kfifo-lifecycle-dispatch256map-20261002/memcpy/compiler/sources/lib/kfifo/source.ll
- `kfifo-lifecycle-dispatch256map-20261002/memcpy/compiler/identity.txt`: abd611042157233c22ddb98914cd5aa1a22b6d0f37edfcac2d7d47be89513d7f  /workspaces/repository/tools/componentizer/plan/x86_ir_pass.cpp
- `kfifo-lifecycle-dispatch256map-20261002/memcpy/compiler/identity.txt`: e2c873446f50c7be42cfa50c661d225776c857c7019d7e60a08943b45a846cd6  /workspaces/repository/results/kfifo-lifecycle-dispatch256map-20261002/memcpy/compiler/x86-ir-pass.so

The extract contains 359 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 131 regular files and read 75 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-lifecycle-dispatch256map-20261002.tar.gz.key-001.csv](kfifo-lifecycle-dispatch256map-20261002.tar.gz.key-001.csv).
