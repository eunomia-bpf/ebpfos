# Lane D — differential oracle (pipe, eventfd, block)

Outcome: reusable differential tester in `tools/difftest/` for three trace
kinds — `pipe` (lane C), `eventfd` (lane Z, compiled `fs/eventfd.c`) and
`block` (lane M1, compiled `drivers/block/brd.c`). One seeded trace is
replayed through two adapters, the full byte stream is compared, and the
first divergence is reported.

What works:
- `check.sh`: for every kind, linux-vs-linux = 0 divergences and
  linux-vs-buggy is caught at the first divergent line (host run).
- `kvm-run.sh`: real KVM guest (4 vCPU). For `eventfd`, the pinned
  `.build/kernel-K-substrate` bzImage; for `block`, the `brd=m` kernel
  `.build/kernel-x86_64` with `brd.ko` loaded and `/dev/ram0` driven. Guest
  Linux log == host Linux log, 0 divergences, both kinds.
- Full byte stream: every read/write/returned region is logged as
  `D<stream-offset> <hex>` and compared, so operation-boundary chunking no
  longer hides a mismatch; payloads are seeded random (`dt_payload`), not a
  fixed pattern.
- eventfd traces exercise value mode, `EFD_SEMAPHORE` reads, 64-bit
  wrap-around, `EAGAIN` on a full (`UINT64_MAX`) counter and on a zero
  counter, and poll masks. Block traces exercise 512 B..16 KiB writes/reads
  at random aligned offsets, overlap and flush.
- Component path: `eventfd_adapter_example.c` / `block_adapter_example.c`
  plus `DIFTTEST_COMPONENT_OBJ` give lanes Z/M1 a small C adapter;
  `kvm-run.sh --kind …` diffs guest vs host.

Raw evidence (untracked, `results/d-difftest-20261001/`):
- `host-check.log` — all three kinds.
- `kvm-eventfd/console.log`, `kvm-block/console.log` — real KVM runs.

Limits: the block host path without `/dev/ram0` falls back to a plain file
(diagnostic only, not a KVM result). brd pages are zeroed by the adapter's
`open()` because the trace contract defines the initial device state as all
zeros; without that, fresh kernel pages differ between runs.
