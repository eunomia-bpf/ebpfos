# M3 restricted callbacks (2026-10-02)

- Block callbacks: unchanged null_blk and NBD passed all phases in KVM.
  Raw: `results/m3-restricted-fault-20261001/`.
- HPET hard IRQ: live native, fault, source and rollback.
  Raw: `results/m3-hpet-live-20261001T204457Z/`.
- Virtio console: `out_intr` on open fd, `control_intr` with QMP hotplugs,
  and `config_intr` passed. Raw: `results/m3-vconsole-live-20261001T211758Z/`,
  `results/m3-vq-control-live-20261001/`,
  `results/m3-config-live-attempt-20261001/`.
- Virtio RNG `random_recv_done`: 16 source IRQs.
  Raw: `results/m3-vq-rng-live-20261001/guest.log`.
- Virtio block `virtblk_config_changed` and `virtblk_done`: QMP resizes and
  direct I/O on open fd. Raw: `results/m3-vblk-config-live-20261001/`,
  `results/m3-vblk-drain-20261002/live2/guest.log`.
- Virtio net `virtnet_config_changed`, `skb_recv_done`, `skb_xmit_done`:
  live QMP or socket workload. Raw: `results/m3-vnet-config-live-20261001/`,
  `results/m3-vnet-rx-live-20261001/`, `results/m3-vnet-tx-live-20261001/`.
- Virtio SCSI `virtscsi_ctrl_done` and `virtscsi_event_done`: live hard IRQ
  cutovers with QMP disks. Raw: `results/m3-vq-drain-20261002/live2/`,
  `results/m3-vq-event-drain-20261002/live-final4/`.
- Virtio balloon `balloon_ack`: live QMP memory targets, native/fault/source/
  rollback. Raw: `results/m3-balloon-20261002/live-committed/`.
- Virtio balloon `stats_request`: unchanged source, IRQ filtered zero imports,
  generic PM wake + work effect; QMP guest stats across all four phases.
  Raw: `results/m3-balloon-stats-20261002/live-final-clean/`.
- Stats route lifecycle: guest unbind removed route 1; bind registered route 2,
  and QMP stats advanced again. Raw: `results/m3-balloon-lifecycle-20261002/live5/`.
- Active teardown: unbind removed source-active route 2; bind created native
  route 3. Raw: `results/m3-balloon-active-teardown-20261002/live-final/`.
- Restricted providers load on the stock verifier; private map images are
  compilation fixtures, not arena isolation.
- Next: SCSI request and console input need generic IRQ-safe imports;
  ramfs needs a shared page-cache effect.
