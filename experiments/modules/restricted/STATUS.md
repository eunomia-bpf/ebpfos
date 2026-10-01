# M3 restricted callbacks (2026-10-01)

- **Live block callbacks:** unchanged null_blk softirq/hrtimer and bandwidth
  timer, plus NBD softirq, passed native, fault, source and rollback in KVM.
  Raw: `results/m3-restricted-fault-20261001/`; see `nbd-summary.md` and `bandwidth-summary.md`.
- **Live HPET hard IRQ:** unchanged callback, generated IRQ route and generic
  shared-status effect. A live `/dev/hpet` fd passed source takeover, fault
  fallback and rollback; mode change to nonperiodic returned to native.
  Raw: `results/m3-hpet-live-20261001T204457Z/`; see `hpet-summary.md`.
- **Live virtio console hard IRQ:** unchanged `out_intr`, two generated callback
  stores and an open `/dev/vport0p1` fd passed fault fallback, 16 source IRQs
  and native return. Raw: `results/m3-vconsole-live-20261001T211758Z/`;
  see `virtio-console-summary.md`.
- **Live virtio RNG hard IRQ:** unchanged `random_recv_done`, generic owner
  binding, generated registration and teardown route, and one generic
  consume-and-complete effect. An open `/dev/hwrng` fd passed native reads,
  one executed fault, 16 source IRQs with no new native entry, and rollback.
  Raw: `results/m3-vq-rng-live-20261001/guest.log`; see
  `virtio-rng-live-summary.md`.
- **Live virtio console control IRQ:** unchanged `control_intr` used one
  generic work effect and a generated queue route. Four QMP port hotplugs
  passed native, fault fallback, source hard IRQ, and native return while
  `/dev/vport0p1` stayed open. Raw:
  `results/m3-vq-control-live-20261001/`; see `virtio-control-live-summary.md`.
- Restricted providers use the stock verifier. Arena isolation is not used;
  verifier semantics, limits and bytecode structure were not changed.
- **Live virtio config IRQ:** unchanged `config_intr` used the generated
  driver-table route and existing work effect. Four QMP hotplugs passed
  native, fault fallback, source no-work hard IRQ, and native return. Raw:
  `results/m3-config-live-attempt-20261001/`; see `virtio-config-live-summary.md`.
- **Live virtio block config IRQ:** unchanged `virtblk_config_changed` used
  the same work effect with its original `virtblk_wq`. Four QMP resizes,
  direct I/O at each new device end, fault fallback and rollback passed.
  Raw: `results/m3-vblk-config-live-20261001/`; see `virtio-blk-config-summary.md`.
- **Live virtio-net config IRQ:** unchanged `virtnet_config_changed` reused
  the work effect and device-table route with zero new effects. Four QMP
  link changes passed native, fault, source and rollback on an open socket.
  Raw: `results/m3-vnet-config-live-20261001/`; see `virtio-net-config-summary.md`.
- Next: inventory the remaining restricted callbacks for reusable effect boundaries.
