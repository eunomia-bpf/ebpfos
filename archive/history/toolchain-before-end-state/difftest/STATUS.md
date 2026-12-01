# Workstream D — differential oracle (pipe, eventfd, block, char, net/veth)

Outcome: reusable differential tester in `tools/difftest/` for six trace
kinds — `pipe` (workstream C), `eventfd` (workstream Z, compiled `fs/eventfd.c`),
`block` (workstream M1, compiled `drivers/block/brd.c`), `char` (workstream M3,
source-derived `drivers/char/mem.c` nodes `/dev/{null,zero,full}`), `net`
(workstream M2/M3, live `dummy0` netdev) and `veth` (`net` on a private `ve0`/`ve1`
pair). One seeded trace is replayed through two adapters, the full byte stream
is compared, and the first divergence is reported.

What works:
- `check.sh`: for every kind, linux-vs-linux = 0 divergences and
  linux-vs-buggy is caught at the first divergent line (host run).  The kind
  set under test is read from `trace.c`'s dispatch and asserted, and
  `trace.c` exits non-zero on an unknown kind — so a misnamed kind can no
  longer generate an empty trace and pass vacuously.
- `kvm-run.sh`: real KVM guest (4 vCPU), guest Linux log == host Linux log,
  0 divergences, all seeded kinds. `eventfd` uses `.build/kernel-K-substrate`;
  `block` uses `.build/kernel-x86_64` with `brd.ko` + `/dev/ram0`; `net`/`veth`
  use the same build with `dummy.ko`/`veth.ko` and the netdev route.
  `DIFTTEST_INIT_PRE` is sourced from `/bin/init-pre`, so guest setup (insmod,
  link up) runs before the replay.
- Full byte stream: every read/write/returned region is logged as
  `D<stream-offset> <hex>` and compared, so operation-boundary chunking
  cannot hide a mismatch; payloads are seeded random (`dt_payload`).
- Traces: eventfd value/semaphore/`EAGAIN`/wrap; block 512 B..16 KiB I/O and
  flush; char mixes `/dev/null`, `/dev/zero`, `/dev/full`, read/write/
  readv/writev of 1 B..24 KiB, `EBADF`, `/dev/full` `ENOSPC` and lseek.
- Component path: `{eventfd,block,char}_adapter_example.c` plus
  `DIFTTEST_COMPONENT_OBJ`; knobs (`DIFTTEST_TRACE_FILE`,
  `DIFTTEST_GUEST_FILES`, `DIFTTEST_COMPONENT_*`) let workstream M3 drive its
  verifier-loaded provider (`archive/history/retired-experiments/modules/{char,net}/run-difftest-kvm.sh`).
- `run-package-differentials.sh`: the repeatable step behind the manifest —
  regenerates the fixture packages with the current generator
  (`archive/history/retired-experiments/modules/batch/run.py --generated-packages --package-only`),
  asserts each regenerated `method_mask` still equals the `packages.tsv` mask
  (generator drift fails the row), then runs each row's driver at every seed
  in its `seeds` cell in real KVM. Adding a passing generated package is a
  manifest row, not a script edit. Verified `DIFTTEST_PACKAGES_PASS` on the
  three rows (char/dummy/veth, 9 runs at seeds 7/99/1234); a wrong committed
  mask fails that row (`DIFTTEST_PACKAGES_FAIL char: regenerated mask 0xce !=
  manifest 0xcf`) while the others still run.

Char differential (real KVM, workstream M3 provider vs native mem.c): seed 7/300
ops and seed 99/500 ops, both 0 divergences (`DIFTTEST_KVM_PASS`) —
`results/m3-char-difftest-{fix2,seed99}/difftest/console.log`.
One divergence found (readv total > 16384 B on `/dev/full` returned only
16384 B) was a real component cap, not a harness artifact: the provider's
read budget was `steps = 4` pages with a 16384-byte clamp. Raised to 16 pages
/ 65536 B; `mem.c` fills whole requests, so it now matches.

Generated-package differential (workstream M3, same driver): the char package
emitted by `tools/componentizer/package/build.py` from `drivers/char/mem.c`
(`null_fops+zero_fops+full_fops`, mask `0xce`) reproduces the same defect —
its `wrapper.py` still carried the pre-fix `steps = 4` / 16384-byte clamp, so
seed 7/300 ops diverged at `V 24576` (component returned 16384). Raising the
generated wrapper to 16 pages / 65536 B (`tools/componentizer/package/
wrapper.py`) and rescaling gives 0 divergences at seed 7/300, seed 99/500 and
seed 1234/800 (`DIFTTEST_KVM_PASS`, `GUEST_LINUX_RC=0`):
`results/omp-char-generated-20261001T192509Z/{run2,run3,run4}/difftest/console.log`.
Run 1 (pre-fix, divergence) is kept as raw evidence at `.../difftest/`.

Net differential (real KVM, workstream M3 generated dummy provider vs native
`dummy0`): the `net` kind drives a live netdev through the netdev route
(`/dev/ebpfos-netdev-route`) using the shared engine in `net_adapter.h`
(`dt_net_*`), so linux/buggy/component adapters differ only in the operation
shim. Determinism: `dt_net_tx`/`dt_net_get_stats` use engine-owned counters
rather than `/proc/net/dev`, which races asynchronous background frames (ARP,
IPv6 DAD/NS); a device-counter delta was observed off by +2 pkts/+1024 B plus
a 28 B IPv6 NS. The generated `dummy` package (`net_device_ops`, mask `0x7e`)
was driven kind by kind: seeds 7/300, 99/500 and 1234/800 all pass with 0
divergences (`DIFTTEST_KVM_PASS`, `GUEST_LINUX_RC=0`) at
`results/omp-net-difftest-20261002T013257Z/difftest/console.log` (stats probe
below) and `...013411Z`/`...013420Z`, and again after the adapter was made
package-generic at `...T022311Z`. `component=405 linux=0 faults=0 mask=0xfe`
(the pre-generic default) and later `component=400 linux=0 faults=0 mask=0x7e`
(the package's own signature) printed by the adapter's close path prove the
route dispatched every operation to the component, so the 0 divergences are
not a native fallback.

Generated-package veth differential (real KVM, workstream M3 generated veth
provider vs native `ve0`): the `veth` trace opens a private `ve0`/`ve1` pair
in the throwaway namespace (rtnetlink `RTM_NEWLINK`/`VETH_INFO_PEER`), leaves
the peer down and address-free so received frames do not loop back, and
exercises the three methods the veth package dispatches: `ndo_start_xmit`
(bit 1), `ndo_set_mac_address` (bit 4) and `ndo_get_iflink` (bit 7, mask
`0x92`). `ip link set ve0 carrier` is skipped (veth rejects `IFLA_CARRIER`
with `EOPNOTSUPP`; carrier follows the peer). The generated `veth` package
passes seeds 7/300, 99/500 and 1234/800 with 0 divergences
(`DIFTTEST_KVM_PASS`, `GUEST_LINUX_RC=0`) at
`results/omp-net-veth-difftest-20261002T022224Z/difftest/console.log` and
`...022333Z`/`...022346Z`. `M3_NET_STATS linux=0 component=190 faults=0
mask=0x92` (resp. 345) printed by the adapter's close path proves the route
dispatched every operation to the component, so the 0 divergences are not a
native fallback.

Raw evidence (untracked, `results/`): `d-difftest-20261001/` (host-check,
kvm-eventfd, kvm-block); `m3-char-difftest-{fix2,seed99}/`;
`omp-net-difftest-20261002T0132{57,7}Z/`, `...T013411Z/`, `...T013420Z/`,
`...T022311Z/`; `omp-net-veth-difftest-20261002T0222{24,33,46}Z/`.  These
older runs, and `omp-char-generated-20261001T192509Z/`, were compressed in
place to `results/<dir>.tar.gz` by the 2026-10-02 disk cleanup; the archive
holds the cited logs (`tar tzf results/<dir>.tar.gz`).  The current
`contributor-reverify6-*` runs stay live on disk.
Re-verification on the current generator: all three passing packages were
regenerated from unchanged sources with the current package code (the stored
`provider.bpf.o`/descriptor predate `803a8eb8`, which added `rebind.py`), and
re-run in real KVM with 0 divergences and `GUEST_LINUX_RC=0`.  Regenerating
again at later commits (`c8f35310`/`9672af65`, `eac36655`, then the current
gitlink `515e6c58`, whose L1 commit added `bpf_ebpfos_effect_atomic_xor8_sign`)
reproduced the same descriptors for the unchanged commits (only
`provider.bpf.o` bytes vary between builds; the arch frontend does not use the
changed `plan/`/`imports/` passes), and the differentials were re-run on each
output.  The current re-verification is against a private kernel build at the
worktree kernel HEAD `33aa758df` (`-00288`; bzImage and modules built in one
`make` so their vermagic matches, since peers rebuild the shared
`.build/kernel-x86_64` mid-run), which the manifest points at:
`contributor-live-{char,dummy,veth}-20261004` (seed 7/300) and their `-s99-`/`-s1234-`
siblings (seeds 99/500, 1234/800), all 0 divergences with `GUEST_LINUX_RC=0`.
The `seeds` cell `7,99,1234` and evidence cell record that three-seed
verification; since the evidence gate below was dropped the cell is
documentary — `check-coverage.sh` no longer binds each evidence dir's trace
seed to it.  The earlier `contributor-reverify6-*` and `contributor-reverify{3,4,5}-*` runs are
kept as prior re-verifications.  `kvm-run.sh` now `sleep 1`s before
`poweroff`: with qemu's `-no-reboot`, the exit could be observed while the
serial tty buffer still held the tail of the guest log, truncating
`GUEST_LINUX_RC` and turning a real pass into a false `DIFTTEST_KVM_FAIL`
(measured 4/8 at seed 1234/800 before the drain, 0/8 after).
`M3_PACKAGE_DIR` on the char driver now takes a `build.py` package directly,
so this is reproducible: `M3_PACKAGE_DIR=<pkg> sh archive/history/retired-experiments/modules/char/run-difftest-kvm.sh`.
Limits: block host path without `/dev/ram0` falls back to a plain file
(diagnostic only); char comparison covers the three mem.c nodes only; the
guest kernel+module must be built in one `make` invocation so their vermagic
prefixes match (a kernel rebuild without the module, or HEAD moving between
them, yields `invalid module format`). veth host runs need
`unshare(CLONE_NEWUSER|CLONE_NEWNET)` (KVM runs enter the guest's own netns).

Coverage guard: `packages.tsv` lists the passing generated packages
(`source`, `candidate`, `kind`, `route`, `package_mask`, `difftest_kind`,
`driver`, `evidence`, `seeds`, `fixture`); `check-coverage.sh`
scans the committed batch table `archive/history/retired-experiments/modules/batch/coverage.tsv` (the
canonical claim) plus every batch coverage table under `results/` for
full-pass rows, accepting the compile column under either name the runner has
used (`package_compile`, or the earlier `compile`), excluding the
source-derived `drivers/block/null_blk/main.c` which needs no differential,
and asserts each is in the manifest.  The gate does not re-read the manifest's
evidence dirs: their contents (`console.log` `GUEST_LINUX_RC=0`, the
`vs component(guest)` `verdict.txt`, the `trace.txt` seed header, and the
`difftest.mask` / `M3_NET_STATS` mask and fault counts) are per-run provenance
that a kernel gitlink move invalidates (a rebuild changes the effect ids), so
binding them forced a re-differential and a repoint on every gitlink move.  The
`evidence`, `seeds` and `package_mask` cells are therefore documentary (what
last verified the row); the binding that a differential exists at all is the
driver guard below — each row's driver runs `DIFTTEST_GUEST_ADAPTER=component`
with `DIFTTEST_KIND=<row kind>` — plus the manifest/kind checks here.  A
full-pass row outside the mirrored fixture set is reported
(`OFF_ADMITTED`) and fails the check rather than being silently dropped,
while any uncovered source, unrecorded fixture, or manifest row whose source
no longer reaches full-pass anywhere (`STALE`, a generation/route regression)
fails too.  It also parses `run.py`'s `FIXTURES`
and asserts every non-source-derived fixture (`null_blk` is source-derived,
not a generated package) has a manifest row, so admitting a new fixture
without a differential is caught instead of silently broadening the claim; a
reformatted fixture dict that parses to no names fails (`FIXTURE_PARSE`)
rather than emptying the check.
It also asserts `run.py`'s `FIELDS` still carries the status columns and fails
(`FIELDS_DRIFT`/`SKIPPED_TABLES`) if a coverage-shaped table has neither
compile column, so a field rename cannot silently shrink the scanned claim to
nothing.  A manifest with a missing column, a duplicated `source` row
(`MANIFEST_DUPLICATE`, where the later row silently won), an unknown `route`
(`MANIFEST_ROUTE`, whose mask would go unbound), a `source` that no longer
exists on disk (`MANIFEST_SOURCE`, a renamed subject still propped up by stale
tables), an empty required cell (`MANIFEST_EMPTY`, e.g. a blank `candidate`
that names nothing), a `candidate` naming no full-pass candidate the
committed table records for that source (`MANIFEST_CANDIDATE`, where a
relabeled or emptied candidate would otherwise stand as an unbound claim),
or a `kind` that disagrees with the kind the batch run
observed (`KIND_MISMATCH`) fails; so does any
off-admitted, uncovered, stale, fixture-less, drift or skipped row.  Each
admitted source must also reach full-pass in the
committed canonical `coverage.tsv` itself (`CANONICAL_WEAK`), so a partial
`run.py` regeneration cannot leave a historical `results/` table standing in
for the claim of record.
`check.sh` runs it after the kind self-tests, so
`DIFTTEST_SELFTEST_PASS` now also means the coverage claim holds.

Driver guard: `check-drivers.sh` takes the driver set from the manifest's
`driver` column (no duplicated list), and asserts every repo path a driver
names — source or script (`package.py`, `build-source-provider.sh`,
`kvm-run.sh`) — exists, that the driver invokes `kvm-run.sh`, sets
`DIFTTEST_GUEST_ADAPTER=component` as an active assignment (not a mention, so
a commented-out line cannot leave the guest native against native), and
declares a single `DIFTTEST_KIND` matching the manifest rows it serves
(multiple assignments fail);
`check.sh` runs it.  This
catches a source removed under the drivers' feet (as `cmd/ebpfos-sha256.c` was
in `2edf90a1`), which otherwise only fails at KVM-run time.
