# m3-vq-event-drain-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 3 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive was already removed before this defect was found; no fresh reread is claimed. See [m3-vq-event-drain-20261002.tar.gz.header-audit.csv](m3-vq-event-drain-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/m3-vq-event-drain-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M3; stored allocation 72,454,144 bytes.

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

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-scsi-event-drain-live-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-scsi-event-drain-live-summary.md):

> The final runs are `results/m3-vq-event-drain-20261002/live-final3/` and
> `live-final4/`; each contains `guest.log` and QMP `hotplug.log`.
> Route and image builds are in
> `results/m3-vq-event-drain-20261002/{route-build,image-final}.log`.
> One prior rebuilt-image attempt missed the phase-1 QMP action and timed out;
> its raw guest and host logs remain under `live-final/`. The host QMP reader
> now retains partial serial lines between reads, which could have caused that
> miss; both reruns with the change passed.
> The SCSI control and virtio-block request drain regressions also passed on
> the combined image before the final formatting-only kernel rebuild:
> `results/m3-vq-event-drain-20261002/` under
> `scsi-control-regression/` and `vblk-regression/`. The guest used Ubuntu
> Clang/LLD 18.1.3 and Linux `7.1.8-00203-g0e43466f034b`.

Recorded command/input/tool observations:

- `m3-vq-event-drain-20261002/scsi-control-regression/guest.log`: [    0.000000] Linux version 7.1.8-00202-g9596e118e876-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #12 SMP PREEMPT_DYNAMIC Fri Oct  2 00:40:58 UTC 2026
- `m3-vq-event-drain-20261002/load1/guest.log`: [    0.000000] Linux version 7.1.8-00202-g9596e118e876 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #11 SMP PREEMPT_DYNAMIC Fri Oct  2 00:32:29 UTC 2026
- `m3-vq-event-drain-20261002/live-final/guest.log`: [    0.000000] Linux version 7.1.8-00203-g0e43466f034b (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #13 SMP PREEMPT_DYNAMIC Fri Oct  2 00:45:22 UTC 2026
- `m3-vq-event-drain-20261002/live-final4/guest.log`: [    0.000000] Linux version 7.1.8-00203-g0e43466f034b (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #13 SMP PREEMPT_DYNAMIC Fri Oct  2 00:45:22 UTC 2026
- `m3-vq-event-drain-20261002/live-final3/guest.log`: [    0.000000] Linux version 7.1.8-00203-g0e43466f034b (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #13 SMP PREEMPT_DYNAMIC Fri Oct  2 00:45:22 UTC 2026
- `m3-vq-event-drain-20261002/vblk-regression/guest.log`: [    0.000000] Linux version 7.1.8-00202-g9596e118e876-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #12 SMP PREEMPT_DYNAMIC Fri Oct  2 00:40:58 UTC 2026
- `m3-vq-event-drain-20261002/live-final2/guest.log`: [    0.000000] Linux version 7.1.8-00203-g0e43466f034b (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #13 SMP PREEMPT_DYNAMIC Fri Oct  2 00:45:22 UTC 2026
- `m3-vq-event-drain-20261002/live1/guest.log`: [    0.000000] Linux version 7.1.8-00202-g9596e118e876-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #12 SMP PREEMPT_DYNAMIC Fri Oct  2 00:40:58 UTC 2026

Observed results (source statements, including failed attempts):

- `m3-vq-event-drain-20261002/provider/filter.log`: context=irq imports=0 rejected=0
- `m3-vq-event-drain-20261002/scsi-control-regression/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-vq-event-drain-20261002/scsi-control-regression/guest.log`: [    0.032430] Kernel command line: console=ttyS0 init=/init panic=-1
- `m3-vq-event-drain-20261002/scsi-control-regression/guest.log`: M3_SCSI_PASS
- `m3-vq-event-drain-20261002/load1/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-vq-event-drain-20261002/load1/guest.log`: [    0.021687] Kernel command line: console=ttyS0 init=/init panic=-1
- `m3-vq-event-drain-20261002/load1/guest.log`: M3_EVENT_DRAIN_CASE count=0 stopped=0 retry=0 error=0 intent=1
- `m3-vq-event-drain-20261002/live1/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-vq-event-drain-20261002/live1/guest.log`: [    0.028084] Kernel command line: console=ttyS0 init=/init panic=-1
- `m3-vq-event-drain-20261002/live1/guest.log`: M3_SCSI_EVENT_PASS
- `m3-vq-event-drain-20261002/provider/frontend.log`: X86_IR_PASS drivers/scsi/virtio_scsi.c /workspaces/repository/results/m3-vq-event-drain-20261002/provider/x86/sources/drivers/scsi/virtio_scsi/source.ll
- `m3-vq-event-drain-20261002/image-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#12)

The extract contains 246 observation/field/table rows from 6 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 157 regular files and read 41 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [m3-vq-event-drain-20261002.tar.gz.key-001.csv](m3-vq-event-drain-20261002.tar.gz.key-001.csv).
