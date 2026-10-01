# M3 restricted callbacks (2026-10-01)

- **Live block callbacks:** unchanged null_blk softirq/hrtimer and bandwidth
  timer, plus NBD softirq, passed all phases in KVM. Raw:
  `results/m3-restricted-fault-20261001/`; see `nbd-summary.md`, `bandwidth-summary.md`.
- **Live HPET hard IRQ:** unchanged callback, generated route and generic
  shared-status effect passed all phases on `/dev/hpet`. Raw:
  `results/m3-hpet-live-20261001T204457Z/`; see `hpet-summary.md`.
- **Live virtio console hard IRQ:** unchanged `out_intr` passed fault fallback,
  16 source IRQs and native return on `/dev/vport0p1`. Raw:
  `results/m3-vconsole-live-20261001T211758Z/`; see `virtio-console-summary.md`.
- **Live virtio RNG hard IRQ:** unchanged `random_recv_done` with generic
  consume-and-complete effect passed native, fault, 16 source IRQs and rollback
  on `/dev/hwrng`. Raw: `results/m3-vq-rng-live-20261001/guest.log`;
  see `virtio-rng-live-summary.md`.
- **Live virtio console control IRQ:** unchanged `control_intr` used the
  generic work effect; four QMP port hotplugs passed all phases with
  `/dev/vport0p1` open. Raw: `results/m3-vq-control-live-20261001/`;
  see `virtio-control-live-summary.md`.
- Restricted providers use the stock verifier without arena isolation or verifier changes.
- **Live virtio config IRQ:** unchanged `config_intr` reused the work route;
  four QMP hotplugs passed all phases. Raw:
  `results/m3-config-live-attempt-20261001/`; see `virtio-config-live-summary.md`.
- **Live virtio block config IRQ:** unchanged `virtblk_config_changed` used
  its original `virtblk_wq`; QMP resizes and direct I/O passed all phases.
  Raw: `results/m3-vblk-config-live-20261001/`; see `virtio-blk-config-summary.md`.
- **Live virtio-net config IRQ:** unchanged `virtnet_config_changed` reused
  the work effect; four QMP link changes passed all phases on an open socket.
  Raw: `results/m3-vnet-config-live-20261001/`; see `virtio-net-config-summary.md`.
- Remaining virtqueue IRQ inventory: 10/12 compile, five remain live-untested;
  drain four, console input one. See `restricted-next-summary.md`.
- **Live virtio-net RX hard IRQ:** unchanged `skb_recv_done` used a new
  generic NAPI effect. Three ping replies per phase passed native, fault,
  source hard IRQ and rollback on an open socket; the earlier config route
  also passed. Raw: `results/m3-vnet-rx-live-20261001/`; see
  `virtio-net-rx-live-summary.md`.
- **Live virtio-net TX hard IRQ:** unchanged `skb_xmit_done` reused NAPI;
  pings passed all phases, zero-weight stayed native, RX/config regressed.
  Raw: `results/m3-vnet-tx-live-20261001/`; see `virtio-net-tx-live-summary.md`.
- Next: shared virtqueue drain effect for block/SCSI completions.
