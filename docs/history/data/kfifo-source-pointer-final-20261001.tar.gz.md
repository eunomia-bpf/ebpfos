# kfifo-source-pointer-final-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-source-pointer-final-20261001.tar.gz`. Run date 2026-10-01 (name); lane KFIFO; stored allocation 1,294,336 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-source-closure-pointer.md](../../../docs/history/toolchain-before-end-state/kfifo-source-closure-pointer.md):

> In `results/kfifo-source-pointer-final-20261001/`, Clang 18.1.3 failed to
> compile the experiment entry at the arena-to-generic pointer cast. Clang
> 19.1.1 compiled and linked it. The four-vCPU KVM verifier then rejected the
> program with `R6 invalid mem access 'scalar'`: the unchanged method read the
> `data` pointer field from an arena object, but its generated BPF did not
> retain that field's arena pointer type. The raw Clang 18 failure, linked BPF
> object, complete verifier log, image hash, and tool identities are in the
> result. The method did **not** execute.

Recorded command/input/tool observations:

- `kfifo-source-pointer-final-20261001/build.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-source-pointer-final-20261001/build.txt`: Ubuntu clang version 19.1.1 (1ubuntu1~24.04.2)
- `kfifo-source-pointer-final-20261001/clang18-compiler.log`: 0.	Program arguments: clang-18 -target bpf -O2 -g -Wall -Wextra -Werror -c /workspaces/repository/experiments/kfifo-source-closure/pointer_probe.bpf.c -o /workspaces/repository/results/kfifo-source-pointer-final-20261001/pointer-clang18.bpf.o
- `kfifo-source-pointer-final-20261001/clang18-compiler.log`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-source-pointer-final-20261001/compiler/tools.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `kfifo-source-pointer-final-20261001/compiler/sources/lib/kfifo/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=implicit-int -Werror=ret

Observed results (source statements, including failed attempts):

- `kfifo-source-pointer-final-20261001/clang18-compiler.log`: fatal error: error in backend: Cannot select: 0x57b9dd1f1920: i64 = addrspacecast[1 -> 0] 0x57b9dd1f1d10, experiments/kfifo-source-closure/pointer_probe.bpf.c:74:18
- `kfifo-source-pointer-final-20261001/clang18-compiler.log`: clang-18: error: clang frontend command failed with exit code 70 (use -v to see invocation)
- `kfifo-source-pointer-final-20261001/compiler/__kfifo_out/codegen.log`: error: kernel/lib/kfifo.c:144:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-source-pointer-final-20261001/compiler/__kfifo_out/codegen.log`: error: kernel/lib/kfifo.c:145:2: in function __kfifo_out i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-source-pointer-final-20261001/summary.txt`: KFIFO_POINTER_LOAD_REJECT errno=13
- `kfifo-source-pointer-final-20261001/summary.txt`: qemu_status=1
- `kfifo-source-pointer-final-20261001/console.log`: processed 46 insns (limit 1000000) max_states_per_insn 0 total_states 3 peak_states 3 mark_read 0
- `kfifo-source-pointer-final-20261001/clang18-compiler.log`: 3.	Running pass 'Function Pass Manager' on module '/workspaces/repository/experiments/kfifo-source-closure/pointer_probe.bpf.c'.
- `kfifo-source-pointer-final-20261001/clang18-compiler.log`: 4.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@kfifo_pointer_probe'
- `kfifo-source-pointer-final-20261001/compiler/__kfifo_in/codegen.log`: error: kernel/lib/kfifo.c:106:2: in function __kfifo_in i32 (ptr, ptr, i32): A call to built-in function 'memcpy' is not supported.
- `kfifo-source-pointer-final-20261001/compiler/__kfifo_init/codegen.log`: error: invalid operand in inline asm: 'bsrq $1,${0:q}' at line 980890
- `kfifo-source-pointer-final-20261001/compiler/__kfifo_init/codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `kfifo-source-pointer-final-20261001/compiler/frontend.log`: X86_IR_PASS lib/kfifo.c /workspaces/repository/results/kfifo-source-pointer-final-20261001/compiler/sources/lib/kfifo/source.ll
- `kfifo-source-pointer-final-20261001/compiler/identity.txt`: 04c7a7d2b289fb01050b6e330a11bf8ba9db5b6b2109495bb97c8f03efcdcab7  /workspaces/repository/tools/componentizer/plan/x86_ir_pass.cpp
- `kfifo-source-pointer-final-20261001/compiler/identity.txt`: 174840fd8d128796ee1357845c85dd4994bfca2288abcb511611ebe4c08b0143  /workspaces/repository/results/kfifo-source-pointer-final-20261001/compiler/x86-ir-pass.so

The extract contains 120 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 44 regular files and read 28 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- kfifo-source-pointer-final-20261001/compiler/sources/lib/kfifo/forms.tsv: structured text exceeds the preview; full table extraction pending

CSV extracts: [kfifo-source-pointer-final-20261001.tar.gz.key-001.csv](kfifo-source-pointer-final-20261001.tar.gz.key-001.csv).
