# tools/difftest — differential oracle (pipe, eventfd, block, char, net/veth)

Reusable differential tester for replaceable-component semantics, shared by
workstream Z (`fs/eventfd.c`), workstream M1 (`drivers/block/brd.c`), workstream M3
(`drivers/char/mem.c`) and workstream M2's netdev track (`drivers/net/{dummy,veth}.c`). One
deterministic trace is replayed through two
implementations; the two line-oriented logs are compared byte for byte and
the first divergence is reported.

Linux is the semantic oracle. A component is correct on a trace when its log
is identical to the Linux log for the same trace.

## Kinds

| Kind | Component under test |
|---|---|
| `pipe` | workstream C's clean component (adapter: `adapter.h`) |
| `eventfd` | workstream Z's compiled `fs/eventfd.c` (adapter: `eventfd_adapter.h`) |
| `block` | workstream M1's compiled `drivers/block/brd.c` (adapter: `block_adapter.h`) |
| `char` | workstream M3's source-derived `drivers/char/mem.c` devices (adapter: `char_adapter.h`) |
| `net` | workstream M2/M3's compiled `drivers/net/dummy.c` behind a live netdev (adapter: `net_adapter.h`) |
| `veth` | workstream M2/M3's compiled `drivers/net/veth.c` on a private `ve0`/`ve1` pair (adapter: `net_adapter.h`) |

Pipe is the phase-1 kind, kept on the same byte-stream comparator.

## Layout

| File | Role |
|---|---|
| `common.{h,c}` | seeded payload (`dt_payload`), CRC-32, byte-stream log/diff |
| `eventfd_adapter.h` | `struct eventfd_adapter` contract |
| `block_adapter.h` | `struct block_adapter` contract |
| `char_adapter.h` | `struct char_adapter` contract (`/dev/null`, `/dev/zero`, `/dev/full`) |
| `net_adapter.h` | `struct net_adapter` contract + shared engine (`dt_net_*`) behind the netdev route |
| `trace.c` | seeded trace generator (`difftest-trace [kind] [seed] [nops]`) |
| `replay.c` | replays a trace through one adapter (`difftest-replay --kind …`) |
| `linux_eventfd_adapter.c` | reference `eventfd(2)` adapter |
| `linux_block_adapter.c` | reference adapter over `/dev/ram0` (in-kernel brd) |
| `linux_char_adapter.c` | reference adapter over `/dev/{null,zero,full}` |
| `linux_net_adapter.c` | reference adapter over a real `dummy0`/veth netdev |
| `buggy_eventfd_adapter.c` | deliberately wrong: ignores `EFD_SEMAPHORE` |
| `buggy_block_adapter.c` | deliberately wrong: corrupts every 4th page write |
| `buggy_char_adapter.c` | deliberately wrong: swallows `ENOSPC`, moving lseek, tail fill |
| `buggy_net_adapter.c` | deliberately wrong: `ndo_set_mac_address` reports success but never commits, so the next get-mac diverges |
| `{eventfd,block,char}_adapter_example.c` | templates for workstreams Z / M1 / M3 |
| `run.sh` | generate + replay + diff on the host |
| `check.sh` | comparator self-test (linux-vs-linux passes, buggy fails) |
| `kvm-run.sh` | same diff across host and a real KVM guest |
| `run-package-differentials.sh` | regenerate + differential every `packages.tsv` row (current generator, real KVM) |
| `run-composed-differentials.sh` | differential every `composed-shapes.tsv` selection in real KVM (composed BusyBox output vs native) |

## Trace format

`difftest-trace [kind] [seed] [nops]` prints a header
`# difftest <kind> trace v1 seed=<seed> ops=<nops>` and one operation per
line. Both replay sides read the seed from the header and regenerate identical
payloads, so payload bytes never travel through the trace file.

`pipe` (phase 1):

```
W <len>        blocking write of len bytes
R <len> [nb]   read of up to len bytes; "nb" = O_NONBLOCK
P              poll readiness of both ends
CR             close the read end
CW             close the write end
```

`eventfd`:

```
O <sem>        open an eventfd; sem=1 selects EFD_SEMAPHORE
W <value> [nb] 8-byte write of <value>; "nb" = O_NONBLOCK
R [nb]         8-byte read; "nb" = O_NONBLOCK
P              poll readiness
X              close
```

`block` (offsets are 512-byte aligned):

```
W <off> <len>  write len bytes derived from the seed at byte offset off
R <off> <len>  read len bytes at byte offset off (captured in the byte stream)
F              flush (fsync)
X              close
```
`char` (`/dev/null`, `/dev/zero`, `/dev/full`; `dev` 0/1/2, `flags` 0=RDONLY,
1=WRONLY, 2=RDWR):

```
O <dev> <flags>       open a device node
W <flags> <len> [nb]  write len bytes; "nb" = O_NONBLOCK
R <flags> <len> [nb]  read up to len bytes (captured in the byte stream)
V <flags> <l1> <l2>   readv of two segments
U <flags> <l1> <l2>   writev of two segments
S <off> <whence>      lseek (whence 0/1/2)
X                     close (reopen follows with a new O)
```

Char traces mix devices, flag sets and reopens. They exercise `/dev/full`'s
`ENOSPC` write, `/dev/zero` zero-fill reads, `EBADF` on a write through
`O_RDONLY` / read through `O_WRONLY`, and lseek on all three; `lseek` returns
0 on all three native devices (`null_lseek`).

`net` (live `dummy0`) / `veth` (private `ve0`/`ve1` pair; `veth` adds `GI`):

```
O <if>                 select the interface (dummy0, or ve0 for veth)
IF <if>                select the interface (alias of O)
AM <aa:bb:cc:dd:ee:ff> set the interface MAC address
GM                     get the interface MAC address
SC <on>                set carrier on/off
GC                     get carrier
SU <on>                set the interface up/down
SP <on>                set promiscuous mode on/off
GF / GI                get iflink (GI = veth peer index; GF = dummy 0)
TX <len> <nframes>     transmit nframes frames of len bytes
ST                     get engine-owned tx/rx counters
```

Every net line echoes the resulting observable, so the first differing field
is the divergence. `TX`/`ST` use engine-owned counters (`dt_net_tx`,
`dt_net_get_stats`), not `/proc/net/dev`, whose device counters race
asynchronous background frames (ARP, IPv6 DAD/NS).

Modeled buffer/device sizes: eventfd counter truncates to 64 bits and wraps;
block trace stays inside a 4 MiB window of the 32 MiB device.

Trace contract (what the generator guarantees, so no call can block):

- no blocking operation is ever emitted without guaranteed progress: the
  pipe buffer model, the eventfd counter model and synchronous block I/O all
  ensure it;
- every eventfd write and read carries `O_NONBLOCK` (all writes are emitted
  `nb`), so the trace never waits on an eventfd;
- a nonblocking write of a non-zero value on a full (`UINT64_MAX`) counter,
  and a nonblocking read on a zero counter, are scheduled as `EAGAIN`;
- the counter is modeled 64-bit wrapping for value mode and decrement-1 for
  semaphore mode, so reads occur only when data is present;
- the initial block-device state is defined to be all zeros and `open()`
  establishes it.

## Adapter contracts

```c
struct eventfd_adapter {
    const char *name;
    void *(*open)(int sem);
    long (*write)(void *st, const void *buf, size_t len, int nonblock);
    long (*read)(void *st, void *buf, size_t len, int nonblock);
    int  (*poll)(void *st);                 /* DT_POLL* bits */
    void (*close_body)(void *st);
};

struct block_adapter {
    const char *name;
    void *(*open)(void);
    long (*write)(void *st, long off, const void *buf, size_t len);
    long (*read)(void *st, long off, void *buf, size_t len);
    long (*flush)(void *st);
    void (*close)(void *st);
};

struct char_adapter {
    const char *name;
    void *(*open)(int dev, int flags);
    long (*read)(void *st, void *buf, size_t len, int nonblock);
    long (*write)(void *st, const void *buf, size_t len, int nonblock);
    long (*lseek)(void *st, long off, int whence);
    long (*readv)(void *st, const char *buf, const size_t *lens,
                  unsigned n, int nonblock);
    long (*writev)(void *st, const char *buf, const size_t *lens,
                   unsigned n, int nonblock);
    void (*close)(void *st);
};
```

Each call returns -1 and sets `errno` like the corresponding syscall.
`DT_POLL*` values are the Linux ABI values.

## Log format and byte-stream comparison

`difftest-replay --kind KIND --adapter NAME < trace.txt` prints one line per
operation:

```
<op> <ret> <errno> <crc32-of-moved-bytes> <pollmask>
```

and, for every read/write that produced bytes, the raw bytes as
`D<stream-offset> <hex>` lines (`DT_HEX_CHUNK` = 32 bytes per line). The
`D<offset>` form makes the comparison independent of where operation
boundaries fall: identical concatenated byte streams produce identical `D`
lines. Payloads are seeded random bytes (`dt_payload`), not a fixed pattern.

## Usage

```sh
tools/difftest/check.sh                       # all kinds: 0 divergences + buggy caught
tools/difftest/run.sh pipe    7 400 linux buggy
tools/difftest/run.sh eventfd 7 400 linux buggy
tools/difftest/run.sh block   7 400 linux linux
tools/difftest/run.sh char    7 400 linux buggy
tools/difftest/run.sh net     7 400 linux buggy   # needs a live dummy0
tools/difftest/run.sh veth    7 400 linux buggy   # needs unshare(CLONE_NEWUSER|CLONE_NEWNET)
```

Workstream component (`--adapter component`): link an object defining
`difftest_component_eventfd_adapter()` / `difftest_component_block_adapter()`
/ `difftest_component_char_adapter()` (copy the matching
`*_adapter_example.c`):

```sh
DIFTTEST_COMPONENT_OBJ=my-eventfd-adapter.o \
  tools/difftest/run.sh eventfd 7 400 linux component
```

For a verifier-loaded component that only runs in a guest:

```sh
DIFTTEST_GUEST_STATIC=1 DIFTTEST_COMPONENT_OBJ=my-obj.o \
  tools/difftest/kvm-run.sh eventfd 7 400        # or: pipe, block, char, net, veth
```

`kvm-run.sh` boots a real KVM guest, replays the trace there, and diffs the
guest log against the host `linux` log. `DIFTTEST_TRACE_FILE` replays a
hand-written trace instead of a generated one; `DIFTTEST_GUEST_ADAPTER`,
`DIFTTEST_COMPONENT_{SRC,CFLAGS,LDFLAGS,STD}`, `DIFTTEST_GUEST_FILES`
(`host:guest` pairs), `DIFTTEST_INIT_PRE` and `DIFTTEST_TIMEOUT` let a workstream
supply its own component and guest files (workstream M3's
`archive/history/retired-experiments/modules/char/run-difftest-kvm.sh` does exactly this). For
`block` it loads `brd.ko` (`DIFTTEST_BRD_KO`, default
`.build/kernel-x86_64/drivers/block/brd.ko`) and drives `/dev/ram0`; the host
fallback when `/dev/ram0` is absent is a plain file and is a diagnostic, not
a KVM result. `DIFTTEST_KERNEL` overrides the bzImage (default
`.build/kernel-K-substrate`). Exit status 0 = zero divergences.
`run-package-differentials.sh` runs the differential for every passing
generated package in one repeatable step, reading `packages.tsv` (the single
source of truth): it regenerates the fixture packages with the current generic
ops generator (`archive/history/retired-experiments/modules/batch/run.py --generated-packages
--package-only`), asserts each regenerated `method_mask` still equals the
row's committed mask (generator drift fails), then runs the row's driver at
each seed in its `seeds` cell in real KVM. Adding a passing generated package
means adding a manifest row, not editing the script. Runs sequentially (the
drivers share `$build`'s `headers_install`).

```sh
tools/difftest/run-package-differentials.sh            # regenerate + differential all rows
DIFFTEST_BUILD=.build/omp-x86_64 DIFFTEST_SEEDS=7,99,1234 \
  tools/difftest/run-package-differentials.sh          # pin build / seeds
```

`DIFFTEST_BUILD`, `DIFFTEST_NOPS`, `DIFFTEST_RUN` and `DIFFTEST_SEEDS` override
the build, trace length, output dir and seeds. Exit status 0 =
`DIFTTEST_PACKAGES_PASS` (every row regenerated to its committed mask and ran
with zero divergences).

`run-composed-differentials.sh` runs the composed-BusyBox differential for
every selection shape in one repeatable step, reading `composed-shapes.tsv`
(the single source of truth). Each row names a peer-produced result tarball
and the admitted-object-set subdirectory holding the selected provider
objects; the script maps those onto the shared real-provider directory by
basename, boots the composed image in real 4-vCPU KVM, and requires
`first_divergence=-1`, `fallbacks=0` and `COMPOSED_GUEST_EXIT 0` — BusyBox
output identical to native. Adding a passing selection shape means adding a
manifest row, not editing the script. Runs sequentially (each shape boots the
same composed image).

```sh
tools/difftest/run-composed-differentials.sh           # differential all shapes
COMPOSED_IMAGE=.build/lk-component-linker/bundle/image.bzImage \
  tools/difftest/run-composed-differentials.sh         # pin the composed image
```

`DIFFTEST_BUILD`, `COMPOSED_IMAGE`, `COMPOSED_PROVIDERS` and `DIFFTEST_RUN`
override the build, composed image, provider dir and output dir. Exit status 0
= `DIFTTEST_COMPOSED_PASS` (every shape composed with identical output).

The providers and the image are a matched pair, not interchangeable: the
`edca11712467dd8e` route image (built with the repo-local
`kernel/ebpfos/function_route.c` and its uninstrumented generated typed stubs)
selects all 30 providers, while an L1 canonical image selects only the one
provider whose namespaced extern it happens to export. A peer rebuild that
replaces or deletes `bundle/image.bzImage` invalidates the run until the route
image is rebuilt; the failure is a missing `bpf_ebpfos_function_arg_shared_*`
extern in the guest BTF, not a differential mismatch.

The generic ops generator is mid-port to C++: `bf36c005` removed the Python
`tools/componentizer/package/build.py` and `arch/ebpf/compile-source.py` that
`archive/history/retired-experiments/modules/batch/run.py` still invokes, so today
`run-package-differentials.sh` reports `package <fixture>: unsupported`
(regeneration is host-only and fails before any KVM run).  The Python
generators are gone by design and MUST NOT be restored; package differentials
resume when the C++ pipeline emits packages.  The cited run used the
last-good pre-removal generator (byte-identical to the evidence committed
before `bf36c005`).

## Evidence

- `results/d-difftest-20261001/host-check.log` — all kinds: linux vs linux
  0 divergences; linux vs buggy caught.
- `results/d-difftest-20261001/kvm-eventfd/console.log` — real KVM guest,
  eventfd, 0 divergences.
- `results/d-difftest-20261001/kvm-block/console.log` — real KVM guest with
  `brd.ko` on `/dev/ram0`, 0 divergences.
- `results/m3-char-difftest-fix2/difftest/console.log` — real KVM guest, char
  kind, workstream M3's source-derived provider vs native `mem.c`: 0 divergences.
  `results/m3-char-difftest-seed99/` is a second seed (99, 500 ops).
- `results/omp-package-differentials-48cdc978-20261005/{char,dummy,veth}-s{7,99,1234}/`
  — the current generator's packages (char mask `0xce`, dummy `0x7e`, veth
  `0x92`) vs a live component in real KVM at seeds 7/300, 99/500 and
  1234/800, 0 divergences, produced by `run-package-differentials.sh` against
  a coherent build (`7.1.8-00303-g48cdc9785170`, kernel `48cdc978`)
  whose bzImage and modules share one vermagic.  `packages.tsv` carries these
  dirs as documentary `evidence`; `check-coverage.sh` does not bind the dirs'
  contents (which a gitlink move invalidates), only that each row's driver
  runs a component differential — see `STATUS.md`.

Older cited runs above were compressed in place to `results/<dir>.tar.gz`
after the 2026-10-02 disk cleanup; the archive holds the cited files
(`tar tzf results/<dir>.tar.gz`), and the reverify6 runs remain live on disk.
