# u-imports-typed-entry-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-typed-entry-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 19,755,008 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/P-STATE-ROOT-PROVENANCE.md](../../../experiments/u-imports/P-STATE-ROOT-PROVENANCE.md):

> These are 227 distinct retained IR names across 29 objects. The section is
> exact for 750 occurrences (56 in both BTF and ELF, 694 in ELF only). Another
> 38 use an LLVM numeric-suffix fallback; their exact ELF identity remains
> unproven. All 788 have at least a candidate section. The raw row-level table
> is `results/u-imports-typed-entry-20261002/state-roots.tsv`.

From [experiments/u-imports/P-TYPED-ENTRY-ADMISSION.md](../../../experiments/u-imports/P-TYPED-ENTRY-ADMISSION.md):

> Raw output and objects:
> `results/u-imports-typed-entry-20261002/`; guest verifier log:
> `results/u-imports-typed-entry-20261002/kvm/guest-syscall.log`. The first
> guest log in that directory shows the original section-name rejection.
> The build uses BTF from P's vmlinux; the guest runs a later kernel image, so
> this is admission evidence for the two compiled callback bodies and frame
> adapter, not proof of source/runtime layout identity. The guest did not call
> the programs or replace native methods. This changes verified-program count
> from 0 to 2 of 37; runtime donor dependency `D_L` is unchanged. Arena compat
> is isolation, not verification.

Recorded command/input/tool observations:

- `u-imports-typed-entry-20261002/debugfs-source/sources/fs/debugfs/file/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=implicit-int -Wer
- `u-imports-typed-entry-20261002/kvm/guest.log`: [    0.000000] Linux version 7.1.8-00193-g72237ebe70b9-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #65 SMP PREEMPT_DYNAMIC Thu Oct  1 23:04:35 UTC 2026
- `u-imports-typed-entry-20261002/kvm/guest-syscall.log`: [    0.000000] Linux version 7.1.8-00193-g72237ebe70b9-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #65 SMP PREEMPT_DYNAMIC Thu Oct  1 23:04:35 UTC 2026
- `u-imports-typed-entry-20261002/tracefs-source/sources/fs/tracefs/inode/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=implicit-int -We

Observed results (source statements, including failed attempts):

- `u-imports-typed-entry-20261002/kvm/guest.log`: PROGRAM ops_provider FAIL fd=-2
- `u-imports-typed-entry-20261002/kvm/qemu-exit-code.txt`: 1
- `u-imports-typed-entry-20261002/kvm/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `u-imports-typed-entry-20261002/kvm/guest.log`: [    0.605942] Kernel command line: console=ttyS0 init=/init panic=-1
- `u-imports-typed-entry-20261002/kvm/guest.log`: LOAD_RESULT -22
- `u-imports-typed-entry-20261002/kvm/guest-syscall.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `u-imports-typed-entry-20261002/kvm/guest-syscall.log`: processed 51 insns (limit 1000000) max_states_per_insn 0 total_states 3 peak_states 3 mark_read 0
- `u-imports-typed-entry-20261002/kvm/guest-syscall.log`: PROGRAM ops_provider PASS fd=5
- `u-imports-typed-entry-20261002/kvm/guest-syscall.log`: LOAD_RESULT 0
- `u-imports-typed-entry-20261002/kvm/guest-syscall.log`: ; if (frame->object_id == 8192ULL) result = default_write_file(0, (char *)(unsigned long)address, count, 0); @ wrapper.c:35
- `u-imports-typed-entry-20261002/kvm/guest-syscall.log`: ; if (frame->object_id == 8192ULL) result = default_read_file(0, (char *)(unsigned long)address, count, 0); @ wrapper.c:52
- `u-imports-typed-entry-20261002/kvm/qemu-syscall-exit-code.txt`: 1

The extract contains 4,277 observation/field/table rows from 14 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 247 regular files and read 114 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-imports-typed-entry-20261002/state-roots.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-typed-entry-20261002/tracefs-read-write-package/missing-file-methods.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-typed-entry-20261002/tracefs-read-write-package/unsupported-methods.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-typed-entry-20261002/debugfs-source/sources/fs/debugfs/file/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-typed-entry-20261002/debugfs-package/missing-file-methods.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-typed-entry-20261002/debugfs-package/unsupported-methods.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-typed-entry-20261002/tracefs-source/sources/fs/tracefs/inode/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-typed-entry-20261002/empty-bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review

10 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-imports-typed-entry-20261002.tar.gz.key-001.csv](u-imports-typed-entry-20261002.tar.gz.key-001.csv).
