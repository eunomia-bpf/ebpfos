# m3-restricted-next-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-restricted-next-20261001.tar.gz`. Run date 2026-10-01 (name); lane M3; stored allocation 54,407,168 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/nbd-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/nbd-summary.md):

> NBD (`drivers/block/nbd.c`) produced one five-instruction, non-sleepable
> `BPF_PROG_TYPE_RAW_TRACEPOINT` program. Its generated PDU layout is 48 bytes
> with status at offset 28. The stock verifier in the real KVM guest loaded it
> (`fd=3`, guest exit 0):
> `results/m3-restricted-next-20261001/nbd-load-final/guest.log`.
> The same loader accepted both rebuilt null_blk programs:
> `results/m3-restricted-next-20261001/nullblk-load-final/guest.log`.

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/restricted-next-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/restricted-next-summary.md):

> `inventory_vq.py` scanned unchanged driver C and recompiled each selected
> source with its saved command in the current shared Kbuild tree. Raw IR,
> compiler logs and callback table are in
> `results/m3-restricted-next-20261001/inventory/`.

Recorded command/input/tool observations:

- `m3-restricted-next-20261001/nbd/command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/m3-restricted-next-20261001/nbd/arch/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -DMODULE '-DKBUILD_MODNAME="nbd"' -MD -MF /workspaces/repository/results/m3-restricted-next-20261001/nbd/source.d -S -emit-llvm /workspaces/repository/kernel/drivers/block/nbd.c -o /workspaces/repository/results/m3-restricted-next-20261001/nbd/source.ll
- `m3-restricted-next-20261001/nbd/arch/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `m3-restricted-next-20261001/nbd/arch/bounds-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/m3-restricted-next-20261001/nbd/arch/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/m3-restricted-next-20261001/nbd/arch/bounds.d -S /workspaces/repository/kernel/kernel/bounds.c -o /workspaces/repository/results/m3-restricted-next-20261001/nbd/arch/bounds.s
- `m3-restricted-next-20261001/nbd/arch/ir-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/m3-restricted-next-20261001/nbd/arch/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/m3-restricted-next-20261001/nbd/arch/eventfd.d -S -emit-llvm /workspaces/repository/kernel/fs/eventfd.c -o /workspaces/repository/results/m3-restricted-next-20261001/nbd/arch/eventfd.ll
- `m3-restricted-next-20261001/nbd/arch/rq-offsets-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/m3-restricted-next-20261001/nbd/arch/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/m3-restricted-next-20261001/nbd/arch/rq-offsets.d -S /workspaces/repository/kernel/kernel/sched/rq-offsets.c -o /workspaces/repository/results/m3-restricted-next-20261001/nbd/arch/rq-offsets.s
- `m3-restricted-next-20261001/nbd-load/guest.log`: [    0.000000] Linux version 7.1.8-00165-g616c847ffa68-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT_DYNAMIC Thu Oct  1 19:32:43 UTC 2026
- `m3-restricted-next-20261001/inventory/drivers/char/virtio_console/sources/drivers/char/virtio_console/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-decla
- `m3-restricted-next-20261001/inventory/drivers/char/hw_random/virtio-rng/sources/drivers/char/hw_random/virtio-rng/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-fu

Observed results (source statements, including failed attempts):

- `m3-restricted-next-20261001/nbd-load/guest.log`: libbpf: BTF loading error: -EINVAL
- `m3-restricted-next-20261001/nbd-load/provider-build.log`: context=softirq imports=0 rejected=0
- `m3-restricted-next-20261001/nullblk-load-final/guest.log`: libbpf: BTF loading error: -EINVAL
- `m3-restricted-next-20261001/nullblk-load-final/provider-build.log`: context=softirq imports=0 rejected=0
- `m3-restricted-next-20261001/nbd/compile.log`: /workspaces/repository/kernel/drivers/block/nbd.c:2749:1: warning: returning 'unsigned int *' from a function with result type 'int *' converts between pointers to integer types with different sign [-Wpointer-sign]
- `m3-restricted-next-20261001/nbd/compile-attempt-0.log`: /workspaces/repository/kernel/drivers/block/nbd.c:2749:1: warning: returning 'unsigned int *' from a function with result type 'int *' converts between pointers to integer types with different sign [-Wpointer-sign]
- `m3-restricted-next-20261001/nullblk-route-generic/route.tsv`: 0 data rows; columns: null_cmd_timer_expired, 248, 16, 0
- `m3-restricted-next-20261001/nbd-provider/layout.tsv`: 1 data rows; columns: command, size, status_offset, timer_offset
- `m3-restricted-next-20261001/nbd-provider/capabilities.tsv`: 0 data rows; columns: import, contexts, may_sleep
- `m3-restricted-next-20261001/nbd-provider/imports-softirq.tsv`: 0 data rows; columns: import, context, status
- `m3-restricted-next-20261001/nbd-load-final/guest.log`: libbpf: Error loading .BTF into kernel: -EINVAL. BTF is optional, ignoring.
- `m3-restricted-next-20261001/nbd-load-final/guest.log`: M3_RESTRICTED_LOAD_PASS programs=1
- `m3-restricted-next-20261001/nbd-load-final/provider-build.log`: context=softirq imports=0 rejected=0
- `m3-restricted-next-20261001/nbd-load-final/provider/layout.tsv`: 1 data rows; columns: command, size, status_offset, timer_offset
- `m3-restricted-next-20261001/nbd-load-final/provider/capabilities.tsv`: 0 data rows; columns: import, contexts, may_sleep
- `m3-restricted-next-20261001/nbd-load-final/provider/imports-softirq.tsv`: 0 data rows; columns: import, context, status

The extract contains 372 observation/field/table rows from 29 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 369 regular files and read 97 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m3-restricted-next-20261001/inventory/drivers/net/virtio_net/sources/drivers/net/virtio_net/forms.tsv: structured text exceeds the preview; full table extraction pending

CSV extracts: [m3-restricted-next-20261001.tar.gz.key-001.csv](m3-restricted-next-20261001.tar.gz.key-001.csv).
