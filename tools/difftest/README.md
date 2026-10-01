# tools/difftest — differential oracle (eventfd, block)

Reusable differential tester for replaceable-component semantics, shared by
lane Z (`fs/eventfd.c`) and lane M1 (`drivers/block/brd.c`). One deterministic
trace is replayed through two implementations; the two line-oriented logs are
compared byte for byte and the first divergence is reported.

Linux is the semantic oracle. A component is correct on a trace when its log
is identical to the Linux log for the same trace.

## Kinds

| Kind | Component under test |
|---|---|
| `pipe` | lane C's clean component (adapter: `adapter.h`) |
| `eventfd` | lane Z's compiled `fs/eventfd.c` (adapter: `eventfd_adapter.h`) |
| `block` | lane M1's compiled `drivers/block/brd.c` (adapter: `block_adapter.h`) |

Pipe is the phase-1 kind, kept on the same byte-stream comparator.

## Layout

| File | Role |
|---|---|
| `common.{h,c}` | seeded payload (`dt_payload`), CRC-32, byte-stream log/diff |
| `eventfd_adapter.h` | `struct eventfd_adapter` contract |
| `block_adapter.h` | `struct block_adapter` contract |
| `trace.c` | seeded trace generator (`difftest-trace [kind] [seed] [nops]`) |
| `replay.c` | replays a trace through one adapter (`difftest-replay --kind …`) |
| `linux_eventfd_adapter.c` | reference `eventfd(2)` adapter |
| `linux_block_adapter.c` | reference adapter over `/dev/ram0` (in-kernel brd) |
| `buggy_eventfd_adapter.c` | deliberately wrong: ignores `EFD_SEMAPHORE` |
| `buggy_block_adapter.c` | deliberately wrong: corrupts every 4th page write |
| `{eventfd,block}_adapter_example.c` | templates for lanes Z / M1 |
| `run.sh` | generate + replay + diff on the host |
| `check.sh` | comparator self-test (linux-vs-linux passes, buggy fails) |
| `kvm-run.sh` | same diff across host and a real KVM guest |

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
```

Lane component (`--adapter component`): link an object defining
`difftest_component_eventfd_adapter()` / `difftest_component_block_adapter()`
(copy the matching `*_adapter_example.c`):

```sh
DIFTTEST_COMPONENT_OBJ=my-eventfd-adapter.o \
  tools/difftest/run.sh eventfd 7 400 linux component
```

For a verifier-loaded component that only runs in a guest:

```sh
DIFTTEST_GUEST_STATIC=1 DIFTTEST_COMPONENT_OBJ=my-obj.o \
  tools/difftest/kvm-run.sh eventfd 7 400        # or: block
```

`kvm-run.sh` boots a real KVM guest, replays the trace there, and diffs the
guest log against the host `linux` log. For `block` it loads `brd.ko`
(`DIFTTEST_BRD_KO`, default `.build/kernel-x86_64/drivers/block/brd.ko`) and
drives `/dev/ram0`; the host fallback when `/dev/ram0` is absent is a plain
file and is a diagnostic, not a KVM result. `DIFTTEST_KERNEL` overrides the
bzImage (default `.build/kernel-K-substrate`). Exit status 0 = zero
divergences.

## Evidence

- `results/d-difftest-20261001/host-check.log` — both kinds: linux vs linux
  0 divergences; linux vs buggy caught.
- `results/d-difftest-20261001/kvm-eventfd/console.log` — real KVM guest,
  eventfd, 0 divergences.
- `results/d-difftest-20261001/kvm-block/console.log` — real KVM guest with
  `brd.ko` on `/dev/ram0`, 0 divergences.
