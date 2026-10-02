# M3 restricted callbacks (2026-10-02)

- **Live block callbacks:** unchanged null_blk and NBD callbacks passed
  all phases. Raw: `results/m3-restricted-fault-20261001/`.
- **Live HPET hard IRQ:** unchanged callback passed all phases on `/dev/hpet`.
  Raw: `results/m3-hpet-live-20261001T204457Z/`; see `hpet-summary.md`.
- **Live virtio console hard IRQ:** unchanged `out_intr` passed fault,
  source and rollback on `/dev/vport0p1`. Raw:
  `results/m3-vconsole-live-20261001T211758Z/`.
- **Live virtio RNG hard IRQ:** unchanged `random_recv_done` passed native,
  fault, 16 source IRQs and rollback. Raw:
  `results/m3-vq-rng-live-20261001/guest.log`.
- **Live virtio console control IRQ:** unchanged `control_intr` passed all
  phases with QMP hotplugs and an open fd. Raw:
  `results/m3-vq-control-live-20261001/`; see `virtio-control-live-summary.md`.
- Restricted providers use the stock verifier without arena isolation or verifier changes.
- **Live virtio config IRQ:** unchanged `config_intr` reused the work route;
  QMP hotplugs passed. Raw: `results/m3-config-live-attempt-20261001/`.
- **Live virtio block config IRQ:** unchanged `virtblk_config_changed` passed
  QMP resizes and direct I/O. Raw: `results/m3-vblk-config-live-20261001/`.
- **Live virtio-net config IRQ:** unchanged `virtnet_config_changed` passed
  all phases with QMP link changes. Raw: `results/m3-vnet-config-live-20261001/`.
- **Live virtio-SCSI control hard IRQ:** unchanged `virtscsi_ctrl_done`
  passed native, fault, eight source IRQs and rollback on open fds. Raw:
  `results/m3-vq-drain-20261002/live2/guest.log`.
- **Live virtio-net RX hard IRQ:** unchanged `skb_recv_done` passed all
  phases on an open socket. Raw: `results/m3-vnet-rx-live-20261001/`.
- **Live virtio-net TX hard IRQ:** unchanged `skb_xmit_done` passed all
  phases; zero-weight stayed native. Raw: `results/m3-vnet-tx-live-20261001/`.
- **Live virtio block hard IRQ:** unchanged `virtblk_done` passed native,
  fault, 32 source hard IRQs and rollback under direct I/O on an open fd.
  Raw: `results/m3-vblk-drain-20261002/live2/guest.log`; see
  `virtio-blk-request-drain-live-summary.md`.
- **Live virtio-SCSI event IRQ:** `virtscsi_event_done` passed all phases
  across four QMP disks. Raw: `results/m3-vq-event-drain-20261002/live-final4/`;
  see `virtio-scsi-event-drain-live-summary.md`.
- **Live virtio balloon wake IRQ:** unchanged `balloon_ack` passed native,
  fault, source and rollback with QMP memory targets. Raw:
  `results/m3-balloon-20261002/live-committed/`; see `virtio-balloon-wake-summary.md`.
- Next: SCSI request and console input need IRQ-safe imports; ramfs needs page cache.
