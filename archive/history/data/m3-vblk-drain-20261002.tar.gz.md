# m3-vblk-drain-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 2 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive was already removed before this defect was found; no fresh reread is claimed. See [m3-vblk-drain-20261002.tar.gz.header-audit.csv](m3-vblk-drain-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/m3-vblk-drain-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M3; stored allocation 53,387,264 bytes.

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

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-blk-request-drain-live-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-blk-request-drain-live-summary.md):

> Raw guest output: `results/m3-vblk-drain-20261002/live2/guest.log`.
> Kbuild route report: `results/m3-vblk-drain-20261002/route-build.log`;
> provider IR, filter and object: `results/m3-vblk-drain-20261002/provider/`.
> The guest reported Linux `7.1.8-00202-g9596e118e876`, Ubuntu
> Clang/LLD 18.1.3. The earlier SCSI control route passed the same fault,
> eight-source-IRQ and rollback oracle on the combined image; raw output is
> `results/m3-vblk-drain-20261002/scsi-regression/guest.log`.

Recorded command/input/tool observations:

- `m3-vblk-drain-20261002/scsi-regression/guest.log`: [    0.000000] Linux version 7.1.8-00201-gd378ff4b2422-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #10 SMP PREEMPT_DYNAMIC Fri Oct  2 00:29:18 UTC 2026
- `m3-vblk-drain-20261002/load1/guest.log`: [    0.000000] Linux version 7.1.8-00199-gaaf9b2265c6b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT_DYNAMIC Fri Oct  2 00:14:32 UTC 2026
- `m3-vblk-drain-20261002/live2/guest.log`: [    0.000000] Linux version 7.1.8-00202-g9596e118e876 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #11 SMP PREEMPT_DYNAMIC Fri Oct  2 00:32:29 UTC 2026
- `m3-vblk-drain-20261002/load3/guest.log`: [    0.000000] Linux version 7.1.8-00199-gaaf9b2265c6b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT_DYNAMIC Fri Oct  2 00:14:32 UTC 2026
- `m3-vblk-drain-20261002/live1/guest.log`: [    0.000000] Linux version 7.1.8-00201-gd378ff4b2422-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #10 SMP PREEMPT_DYNAMIC Fri Oct  2 00:29:18 UTC 2026
- `m3-vblk-drain-20261002/load2/guest.log`: [    0.000000] Linux version 7.1.8-00199-gaaf9b2265c6b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT_DYNAMIC Fri Oct  2 00:14:32 UTC 2026
- `m3-vblk-drain-20261002/provider/x86/sources/drivers/block/virtio_blk/command.txt`: clang -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=implicit-int -Werr

Observed results (source statements, including failed attempts):

- `m3-vblk-drain-20261002/provider/filter.log`: context=irq imports=0 rejected=0
- `m3-vblk-drain-20261002/scsi-regression/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-vblk-drain-20261002/scsi-regression/guest.log`: [    0.028979] Kernel command line: console=ttyS0 init=/init panic=-1
- `m3-vblk-drain-20261002/scsi-regression/guest.log`: M3_SCSI_PASS
- `m3-vblk-drain-20261002/load1/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-vblk-drain-20261002/load1/guest.log`: [    0.288742] Kernel command line: console=ttyS0 init=/init panic=-1
- `m3-vblk-drain-20261002/load1/guest.log`: processed 49 insns (limit 1000000) max_states_per_insn 0 total_states 2 peak_states 2 mark_read 0
- `m3-vblk-drain-20261002/load2/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-vblk-drain-20261002/load2/guest.log`: [    0.021673] Kernel command line: console=ttyS0 init=/init panic=-1
- `m3-vblk-drain-20261002/load2/guest.log`: M3_VBLK_DRAIN_CASE count=0 retry=0 error=0 intent=1
- `m3-vblk-drain-20261002/provider/frontend.log`: X86_IR_PASS drivers/block/virtio_blk.c /workspaces/repository/results/m3-vblk-drain-20261002/provider/x86/sources/drivers/block/virtio_blk/source.ll
- `m3-vblk-drain-20261002/image-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#10)

The extract contains 176 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 98 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [m3-vblk-drain-20261002.tar.gz.key-001.csv](m3-vblk-drain-20261002.tar.gz.key-001.csv).
