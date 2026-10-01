# M3 restricted callbacks (2026-10-01)

- **Live KVM pass:** null_blk request completion under `irqmode=1` softirq
  and `irqmode=2` hrtimer, each with native, executed-fault fallback,
  component and return-to-native phases. Raw:
  `results/m3-restricted-fault-20261001/mode-{1,2}/guest.log`.
- The non-sleepable callbacks came from unchanged `drivers/block/null_blk/main.c`;
  the compile-time context filter admitted zero unresolved imports. Native BTF
  generated the request/timer offsets and in-Kbuild registration route.
  One generic block-completion effect kind, zero arch headers and zero driver
  edits. Details: `results/m3-restricted-live-20261001g/`.
- Unchanged NBD softirq callback took over live `/dev/nbd0` read/write,
  including executed-fault fallback and native return. Raw and cost:
  `nbd-summary.md`.
- Unchanged null_blk bandwidth hrtimer callback took over a throttled queue
  with executed-fault fallback and native return. Raw and cost:
  `bandwidth-summary.md`.
- **Live HPET hard IRQ pass:** unchanged `drivers/char/hpet.c` callback,
  generated `request_threaded_irq` route, shared-status effect and private
  MMIO image. A live `/dev/hpet` fd passed native, executed-fault fallback,
  source-provider takeover and native return. The source program completed
  64 hard IRQs with zero new native entries and zero faults. Context filter:
  zero imports. Raw: `results/m3-hpet-live-20261001T204457Z/`; cost and
  mode boundary: `hpet-summary.md`.
- With the route still active, a live change to nonperiodic HPET ran 63
  interrupts natively. Restoring periodic mode ran 64 more in the component;
  native entries stayed fixed. The final rollback reached 191 native entries.
- **Live virtio console hard IRQ pass:** unchanged `out_intr` callback, two
  generated callback-store routes, zero unresolved imports. One open
  `/dev/vport0p1` fd passed executed-fault fallback (one fault, 16 native
  completions), source takeover (16 hard IRQ completions, zero new native
  entries) and return to native (native count 32). The same image reran HPET.
  Raw: `results/m3-vconsole-live-20261001T211758Z/`; cost and boundary:
  `virtio-console-summary.md`. Zero new effects or arch headers.
- Stock verifier throughout; no arena isolation, verifier changes or bytecode hiding.
- Virtqueue scan: nine callbacks in shared Kbuild; isolated Kbuild adds
  virtio-rng. Its unchanged callback now compiles as non-sleepable BPF and
  loads on the stock verifier in KVM (optional BTF metadata rejected).
  Raw: `results/m3-vq-rng-provider-load-20261001/guest.log`; details:
  `virtio-rng-provider-summary.md`. Next: generic effect and live owner route.
