# Lane D — differential oracle (pipe, eventfd, block, char)

Outcome: reusable differential tester in `tools/difftest/` for four trace
kinds — `pipe` (lane C), `eventfd` (lane Z, compiled `fs/eventfd.c`),
`block` (lane M1, compiled `drivers/block/brd.c`) and `char` (lane M3,
source-derived `drivers/char/mem.c` nodes `/dev/{null,zero,full}`). One seeded
trace is replayed through two adapters, the full byte stream is compared, and
the first divergence is reported.

What works:
- `check.sh`: for every kind, linux-vs-linux = 0 divergences and
  linux-vs-buggy is caught at the first divergent line (host run).
- `kvm-run.sh`: real KVM guest (4 vCPU), guest Linux log == host Linux log,
  0 divergences, all seeded kinds. `eventfd` uses `.build/kernel-K-substrate`;
  `block` uses `.build/kernel-x86_64` with `brd.ko` + `/dev/ram0`.
- Full byte stream: every read/write/returned region is logged as
  `D<stream-offset> <hex>` and compared, so operation-boundary chunking
  cannot hide a mismatch; payloads are seeded random (`dt_payload`).
- Traces: eventfd value/semaphore/`EAGAIN`/wrap; block 512 B..16 KiB I/O and
  flush; char mixes `/dev/null`, `/dev/zero`, `/dev/full`, read/write/
  readv/writev of 1 B..24 KiB, `EBADF`, `/dev/full` `ENOSPC` and lseek.
- Component path: `{eventfd,block,char}_adapter_example.c` plus
  `DIFTTEST_COMPONENT_OBJ`; knobs (`DIFTTEST_TRACE_FILE`,
  `DIFTTEST_GUEST_FILES`, `DIFTTEST_COMPONENT_*`) let lane M3 drive its
  verifier-loaded provider (`experiments/modules/char/run-difftest-kvm.sh`).

Char differential (real KVM, lane M3 provider vs native mem.c): seed 7/300
ops and seed 99/500 ops, both 0 divergences (`DIFTTEST_KVM_PASS`) —
`results/m3-char-difftest-{fix2,seed99}/difftest/console.log`.
One divergence found (readv total > 16384 B on `/dev/full` returned only
16384 B) was a real component cap, not a harness artifact: the provider's
read budget was `steps = 4` pages with a 16384-byte clamp. Raised to 16 pages
/ 65536 B; `mem.c` fills whole requests, so it now matches.

Generated-package differential (lane M3, same driver): the char package
emitted by `tools/componentizer/package/build.py` from `drivers/char/mem.c`
(`null_fops+zero_fops+full_fops`, mask `0xce`) reproduces the same defect —
its `wrapper.py` still carried the pre-fix `steps = 4` / 16384-byte clamp, so
seed 7/300 ops diverged at `V 24576` (component returned 16384). Raising the
generated wrapper to 16 pages / 65536 B (`tools/componentizer/package/
wrapper.py`) and rescaling gives 0 divergences at seed 7/300, seed 99/500 and
seed 1234/800 (`DIFTTEST_KVM_PASS`, `GUEST_LINUX_RC=0`):
`results/omp-char-generated-20261001T192509Z/{run2,run3,run4}/difftest/console.log`.
Run 1 (pre-fix, divergence) is kept as raw evidence at `.../difftest/`.

Raw evidence (untracked, `results/`): `d-difftest-20261001/` (host-check,
kvm-eventfd, kvm-block); `m3-char-difftest-{fix2,seed99}/`.
Limits: block host path without `/dev/ram0` falls back to a plain file
(diagnostic only); char comparison covers the three mem.c nodes only.
