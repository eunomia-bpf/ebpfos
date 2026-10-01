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
- All restricted providers used the stock verifier. Arena isolation was not
  used. No verifier semantics, limits or bytecode structure changed.
- Next generic step: exercise the IRQ event effect on a second callback,
  then expand its mode coverage only where source and live effects match.
