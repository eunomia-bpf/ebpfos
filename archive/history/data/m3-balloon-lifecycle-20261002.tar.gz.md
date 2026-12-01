# m3-balloon-lifecycle-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-balloon-lifecycle-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M3; stored allocation 43,847,680 bytes.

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

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-balloon-lifecycle-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-balloon-lifecycle-summary.md):

> The already source-derived, non-sleepable `stats_request` component and
> in-Kbuild generated route passed a fifth real KVM phase. After native, fault,
> source and rollback phases, the guest unbound `virtio_balloon` through sysfs.
> The old restricted-work route ID 1 disappeared. Binding the same live virtio
> device again registered ID 2; its native callback handled a new stats
> request. QMP `guest-stats.last-update` advanced from 1790905818 to 1790905819
> across the rebind. The guest ran Linux `7.1.8-00209-g5062a5178938`, built
> with Ubuntu Clang/LLD 18.1.3. Raw guest and QMP logs:
> `results/m3-balloon-lifecycle-20261002/live5/`.

Recorded command/input/tool observations:

- `m3-balloon-lifecycle-20261002/live2/guest.log`: [    0.000000] Linux version 7.1.8-00209-g5062a5178938 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT_DYNAMIC Fri Oct  2 01:39:39 UTC 2026
- `m3-balloon-lifecycle-20261002/live4/guest.log`: [    0.000000] Linux version 7.1.8-00209-g5062a5178938 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #10 SMP PREEMPT_DYNAMIC Fri Oct  2 01:47:19 UTC 2026
- `m3-balloon-lifecycle-20261002/live3/guest.log`: [    0.000000] Linux version 7.1.8-00209-g5062a5178938 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #10 SMP PREEMPT_DYNAMIC Fri Oct  2 01:47:19 UTC 2026
- `m3-balloon-lifecycle-20261002/live1/guest.log`: [    0.000000] Linux version 7.1.8-00209-g5062a5178938 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT_DYNAMIC Fri Oct  2 01:39:39 UTC 2026
- `m3-balloon-lifecycle-20261002/live5/guest.log`: [    0.000000] Linux version 7.1.8-00209-g5062a5178938 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #10 SMP PREEMPT_DYNAMIC Fri Oct  2 01:47:19 UTC 2026

Observed results (source statements, including failed attempts):

- `m3-balloon-lifecycle-20261002/live2/guest.log`: M3_STATS_REMOVE_FAIL
- `m3-balloon-lifecycle-20261002/image-hotplug.log`: CC      drivers/net/net_failover.o
- `m3-balloon-lifecycle-20261002/live3/guest.log`: M3_STATS_REMOVE_FAIL
- `m3-balloon-lifecycle-20261002/live1/guest.log`: M3_STATS_REMOVE_FAIL
- `m3-balloon-lifecycle-20261002/live2/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-balloon-lifecycle-20261002/live4/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1 pcie_ports=native
- `m3-balloon-lifecycle-20261002/image-hotplug.log`: Kernel: arch/x86/boot/bzImage is ready  (#10)
- `m3-balloon-lifecycle-20261002/live3/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-balloon-lifecycle-20261002/live1/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-balloon-lifecycle-20261002/live1/stats.log`: RuntimeError: {'error': {'class': 'GenericError', 'desc': "Bus 'pcie.0' does not support hotplugging"}}
- `m3-balloon-lifecycle-20261002/live5/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-balloon-lifecycle-20261002/live5/guest.log`: M3_STATS_PASS

The extract contains 12 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 68 regular files and read 18 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m3-balloon-lifecycle-20261002.tar.gz.key-001.csv](m3-balloon-lifecycle-20261002.tar.gz.key-001.csv).
