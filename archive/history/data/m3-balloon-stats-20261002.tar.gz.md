# m3-balloon-stats-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 3 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive was already removed before this defect was found; no fresh reread is claimed. See [m3-balloon-stats-20261002.tar.gz.header-audit.csv](m3-balloon-stats-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/m3-balloon-stats-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M3; stored allocation 36,114,432 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/STATUS.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/STATUS.md):

> - Block callbacks: unchanged null_blk and NBD passed all phases in KVM.
>   Raw: `results/m3-restricted-fault-20261001/`.
> - HPET hard IRQ: live native, fault, source and rollback.
>   Raw: `results/m3-hpet-live-20261001T204457Z/`.
> - Virtio console: `out_intr` on open fd, `control_intr` with QMP hotplugs,
>   and `config_intr` passed. Raw: `results/m3-vconsole-live-20261001T211758Z/`,
>   `results/m3-vq-control-live-20261001/`,
>   `results/m3-config-live-attempt-20261001/`.
> - Virtio RNG `random_recv_done`: 16 source IRQs.
>   Raw: `results/m3-vq-rng-live-20261001/guest.log`.
> - Virtio block `virtblk_config_changed` and `virtblk_done`: QMP resizes and
>   direct I/O on open fd. Raw: `results/m3-vblk-config-live-20261001/`,
>   `results/m3-vblk-drain-20261002/live2/guest.log`.
> - Virtio net `virtnet_config_changed`, `skb_recv_done`, `skb_xmit_done`:
>   live QMP or socket workload. Raw: `results/m3-vnet-config-live-20261001/`,
>   `results/m3-vnet-rx-live-20261001/`, `results/m3-vnet-tx-live-20261001/`.
> - Virtio SCSI `virtscsi_ctrl_done` and `virtscsi_event_done`: live hard IRQ
>   cutovers with QMP disks. Raw: `results/m3-vq-drain-20261002/live2/`,
>   `results/m3-vq-event-drain-20261002/live-final4/`.
> - Virtio balloon `balloon_ack`: live QMP memory targets, native/fault/source/
>   rollback. Raw: `results/m3-balloon-20261002/live-committed/`.
> - Virtio balloon `stats_request`: unchanged source, IRQ filtered zero imports,
>   generic PM wake + work effect; QMP guest stats across all four phases.
>   Raw: `results/m3-balloon-stats-20261002/live-final-clean/`.
> - Stats route lifecycle: guest unbind removed route 1; bind registered route 2,
>   and QMP stats advanced again. Raw: `results/m3-balloon-lifecycle-20261002/live5/`.
> - Active teardown: unbind removed source-active route 2; bind created native
>   route 3. Raw: `results/m3-balloon-active-teardown-20261002/live-final/`.
> - Restricted providers load on the stock verifier; private map images are
>   compilation fixtures, not arena isolation.
> - Next: SCSI request and console input need generic IRQ-safe imports;
>   ramfs needs a shared page-cache effect.

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-balloon-stats-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-balloon-stats-summary.md):

> A generated in-Kbuild route replaced one callback store, registered one
> `stats_vq` owner and covered remove and freeze teardown paths. The new
> generic restricted PM-work effect holds the native stop lock, applies the
> wakeup mask and `pm_stay_awake` under the native wake lock, then queues the
> freezable work.
> An invalid component result deactivates the route and invokes the native
> callback. The route pass also now checks the owner base when matching a field
> offset; the existing virtio-console work route still finds its single store
> (`results/m3-balloon-stats-20261002/control-route-regression.log`).

Recorded command/input/tool observations:

- `m3-balloon-stats-20261002/live-final-clean/guest.log`: [    0.000000] Linux version 7.1.8-00209-g5062a5178938 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT_DYNAMIC Fri Oct  2 01:39:39 UTC 2026
- `m3-balloon-stats-20261002/live-final/guest.log`: [    0.000000] Linux version 7.1.8-00208-g2bf293bb97c8-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #8 SMP PREEMPT_DYNAMIC Fri Oct  2 01:37:55 UTC 2026
- `m3-balloon-stats-20261002/live-committed/guest.log`: [    0.000000] Linux version 7.1.8-00208-g2bf293bb97c8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #7 SMP PREEMPT_DYNAMIC Fri Oct  2 01:34:55 UTC 2026
- `m3-balloon-stats-20261002/live1/guest.log`: [    0.000000] Linux version 7.1.8-00207-g08c45997813a-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT_DYNAMIC Fri Oct  2 01:31:01 UTC 2026
- `m3-balloon-stats-20261002/provider/x86/sources/drivers/virtio/virtio_balloon/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=implicit-i

Observed results (source statements, including failed attempts):

- `m3-balloon-stats-20261002/provider/filter.log`: context=irq imports=0 rejected=0
- `m3-balloon-stats-20261002/image-committed.log`: Kernel: arch/x86/boot/bzImage is ready  (#7)
- `m3-balloon-stats-20261002/image.log`: Kernel: arch/x86/boot/bzImage is ready  (#6)
- `m3-balloon-stats-20261002/live-final-clean/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-balloon-stats-20261002/live-final-clean/guest.log`: M3_STATS_PASS
- `m3-balloon-stats-20261002/live-final/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-balloon-stats-20261002/live-final/guest.log`: M3_STATS_PASS
- `m3-balloon-stats-20261002/image-final.log`: Kernel: arch/x86/boot/bzImage is ready  (#8)
- `m3-balloon-stats-20261002/image-final-clean.log`: Kernel: arch/x86/boot/bzImage is ready  (#9)
- `m3-balloon-stats-20261002/live1/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-balloon-stats-20261002/live1/guest.log`: M3_STATS_PASS
- `m3-balloon-stats-20261002/provider/frontend.log`: X86_IR_PASS drivers/virtio/virtio_balloon.c /workspaces/repository/results/m3-balloon-stats-20261002/provider/x86/sources/drivers/virtio/virtio_balloon/source.ll

The extract contains 148 observation/field/table rows from 6 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 93 regular files and read 39 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m3-balloon-stats-20261002.tar.gz.key-001.csv](m3-balloon-stats-20261002.tar.gz.key-001.csv).
