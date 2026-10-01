# M3 restricted callbacks (2026-10-01)

- **Live KVM pass:** `results/m3-restricted-live-20261001g/` has raw 4-vCPU
  guest logs for null_blk `irqmode=1` (softirq) and `irqmode=2` (hrtimer).
  Each mode kept `/dev/nullb0` open while direct 4 KiB read/write and `dd`
  passed native, fault fallback, component, and return-to-native phases.
- Fault injection used an active route with no provider: one fault disabled
  the route, and five requests completed natively in each mode. After stock
  verifier load, component mode completed five requests with zero new native
  entries and zero faults. Five were observed in serving-softirq context for
  mode 1; five in hardirq context for mode 2. Native count rose from 5 to 10
  after switching back. Both guest oracles exited 0.
- Executed-fault fallback also passes: a separately verified non-sleepable
  fixture returns an invalid completion result in each context. Each mode
  records one fault, five native completions, zero component completions and
  an inactive route, then passes source-derived takeover and native return.
  Raw: `results/m3-restricted-fault-20261001/mode-{1,2}/guest.log`.
- The two 5-instruction `BPF_PROG_TYPE_RAW_TRACEPOINT` entries come from
  unchanged `drivers/block/null_blk/main.c` callbacks. Recursive extraction
  includes their pure request/PDU helpers. A generated block-completion
  adapter stages terminal completion until BPF returns; the compile-time
  context filter admits zero unresolved imports. Arena isolation is not used.
- Native BTF generates request size 248, timer offset 16, status offset 0,
  and the `blk_mq_ops.complete` route header. An in-Kbuild LLVM pass replaces
  the selected `hrtimer_setup` callback operand with a generated trampoline.
  The generic L1 block route executes in original context and commits once
  or calls the native callback on fault. No verifier semantics or limits changed.
- Incremental cost: one generic block-completion effect kind (no kfunc),
  0 arch headers, 0 driver-source edits; 275 L1 route lines, 25 UAPI lines,
  11 L1 declaration lines, 6 generated route-header lines, 88 LLVM route-pass
  lines, 57 native-BTF generator lines. The KVM image carries a dirty suffix
  because other lanes edited the shared kernel during the run.
- Softirq-only extension: unchanged `drivers/block/nbd.c` callback compiled
  with zero imports, stock-verifier loaded, and took over live `/dev/nbd0`
  read/write in KVM, including executed-fault fallback and native return.
  Rebuilt null_blk passed both live modes. Raw and cost: `nbd-summary.md`.
- Queue-wake hrtimer `nullb_bwtimer_fn` builds with zero imports and loads in
  KVM; no live route yet. Raw and cost: `bandwidth-summary.md`.
- Next: generic L1 queue-timer effect and generated route; live throttled
  null_blk takeover with fault fallback and native return.
