# M3 restricted callbacks (2026-10-01)

- **Live null_blk softirq and hrtimer:** unchanged `main.c`, generated
  registration route and one generic block-completion effect. Native,
  executed-fault fallback, component and rollback passed in KVM. Raw:
  `results/m3-restricted-fault-20261001/mode-{1,2}/guest.log`.
- **Live NBD softirq:** unchanged callback took over `/dev/nbd0` read/write,
  including fault fallback and native return. See `nbd-summary.md`.
- **Live null_blk bandwidth hrtimer:** source callback took over a throttled
  queue with fallback and rollback. See `bandwidth-summary.md`.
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
- Virtqueue inventory: 12 callbacks across six sources; nine have IR stores
  in the shared Kbuild config. Isolated Kbuild added virtio-rng. See
  `virtqueue-inventory-summary.md` and `virtio-rng-selection.md`.
- The native-BTF owner binder matched all nine shared compiled callbacks;
  raw: `results/m3-vq-owner-scan-20261001/`. See
  `virtqueue-owner-scan-summary.md` for the remaining effect boundary.
- **Live virtio console control IRQ:** unchanged `control_intr` used one
  generic work effect and a generated queue route. Four QMP port hotplugs
  passed native, fault fallback, source hard IRQ, and native return while
  `/dev/vport0p1` stayed open. Raw:
  `results/m3-vq-control-live-20261001/`; see `virtio-control-live-summary.md`.
- Restricted providers use the stock verifier. Arena isolation is not used;
  verifier semantics, limits and bytecode structure were not changed.
- **Config IRQ provider:** unchanged `config_intr` loaded on the stock verifier in
  KVM; bits 0/2 yielded work/no-work, zero imports. Raw: `results/m3-config-cases-20261001/`; see `virtio-config-provider-summary.md`.
- Next: accept valid no-work intent, route a live config IRQ, and test fallback/rollback.
