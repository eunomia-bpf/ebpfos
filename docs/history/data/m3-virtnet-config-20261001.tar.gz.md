# m3-virtnet-config-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-virtnet-config-20261001.tar.gz`. Run date 2026-10-01 (name); lane M3; stored allocation 4,116,480 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-net-config-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-net-config-summary.md):

> Raw provider and generated route: `results/m3-virtnet-config-20261001/`;
> stock-verifier load: `results/m3-virtnet-config-load-20261001/guest.log`;
> live guest and QMP output: `results/m3-vnet-config-live-20261001/`.

Recorded command/input/tool observations:

- `m3-virtnet-config-20261001/provider/x86/sources/drivers/net/virtio_net/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=implicit-int -We

Observed results (source statements, including failed attempts):

- `m3-virtnet-config-20261001/provider/filter.log`: context=irq imports=0 rejected=0
- `m3-virtnet-config-20261001/all-device-routes.tsv`: 2 data rows; columns: config_intr, virtio_console, virtcons_probe, virtcons_remove, 824, 840, 48, system_percpu_wq
- `m3-virtnet-config-20261001/kernel-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#6)
- `m3-virtnet-config-20261001/provider/layout.tsv`: 3 data rows; columns: field, offset
- `m3-virtnet-config-20261001/provider/imports.tsv`: 0 data rows; columns: import, context, status
- `m3-virtnet-config-20261001/provider/route.tsv`: 0 data rows; columns: virtnet_config_changed, virtio_net_driver, virtnet_probe, virtnet_remove, none, 840, 112, system_percpu_wq
- `m3-virtnet-config-20261001/provider/capabilities.tsv`: 0 data rows; columns: import, contexts, may_sleep
- `m3-virtnet-config-20261001/provider/owner-bind.tsv`: 0 data rows; columns: virtnet_config_changed, direct, 840
- `m3-virtnet-config-20261001/provider/frontend.log`: X86_IR_PASS drivers/net/virtio_net.c /workspaces/repository/results/m3-virtnet-config-20261001/provider/x86/sources/drivers/net/virtio_net/source.ll

The extract contains 50 observation/field/table rows from 6 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 35 regular files and read 21 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m3-virtnet-config-20261001/provider/x86/sources/drivers/net/virtio_net/forms.tsv: structured text exceeds the preview; full table extraction pending

CSV extracts: [m3-virtnet-config-20261001.tar.gz.key-001.csv](m3-virtnet-config-20261001.tar.gz.key-001.csv).
