# tools/difftest — pipe differential oracle

Reusable differential tester for pipe semantics, shared by lane C (clean
component) and lane Z (compat component). One deterministic trace is replayed
through two implementations; the two line-oriented logs are compared byte for
byte and the first divergence is reported.

Linux is the semantic oracle. A component is correct on a trace when its log
is identical to the Linux log for the same trace.

## Layout

| File | Role |
|---|---|
| `adapter.h` | `struct pipe_adapter` contract (open/write/read/poll/close_end) |
| `trace.c` | seeded trace generator (`difftest-trace`) |
| `replay.c` | replays a trace through one adapter (`difftest-replay`) |
| `linux_adapter.c` | reference adapter over a real `pipe2` + `poll` pipe |
| `buggy_adapter.c` | deliberately wrong adapter (drops 1 byte on writes > 1000) |
| `component_adapter_example.c` | template for lanes C and Z |
| `run.sh` | generate + replay + diff on the host |
| `check.sh` | comparator self-test (linux-vs-linux must pass, buggy must fail) |
| `kvm-run.sh` | same diff across host and a KVM guest |

## Trace format

`difftest-trace [seed] [nops]` prints one operation per line to stdout:

```
W <len>        blocking write of len bytes
R <len> [nb]   read of up to len bytes; "nb" = O_NONBLOCK
P              poll readiness of both ends
CR             close the read end
CW             close the write end
```

The generator models the buffer so no blocking call can ever wait: a blocking
write is emitted only when it fits the modeled free space or the read end is
gone (EPIPE), a blocking read only when the bytes are buffered or the writer
is closed (partial read / EOF). Nonblocking reads and poll calls explore the
live stages (EAGAIN, POLLIN/POLLOUT). Closes are scheduled near the end so
EPIPE (write after `CR`) and EBADF (either operation after both ends close)
are reached. A trace covers writes of 1 B .. 8192 B (above and below
`PIPE_BUF`), partial writes and partial reads, `EAGAIN`, `EPIPE`, `EBADF`,
and poll masks including `POLLHUP`/`POLLERR`/`POLLNVAL`.

## Adapter contract

```c
struct pipe_adapter {
    const char *name;
    void *(*open)(void);
    long (*write)(void *st, const void *buf, size_t len);
    long (*read)(void *st, void *buf, size_t len, int nonblock);
    int  (*poll)(void *st);                 /* DT_POLL* bits */
    void (*close_end)(void *st, int which); /* DT_END_READ / DT_END_WRITE */
};
```

Each call returns -1 and sets `errno` like the corresponding syscall.
`poll` returns `DT_POLLIN|DT_POLLOUT|DT_POLLERR|DT_POLLHUP|DT_POLLNVAL`
OR-ed over both ends; a closed end contributes `DT_POLLNVAL`. The
`DT_POLL*` values are the Linux ABI values, so a Linux-based adapter passes
`poll(2)` revents through unchanged.

## Log format

`difftest-replay --adapter NAME < trace.txt` prints one line per operation:

```
<op> <ret> <errno> <crc32-of-returned-bytes> <pollmask>
```

`crc32` is computed over exactly the bytes returned by a successful `read`
(the write side always writes the deterministic pattern `'W' + (len & 7)`);
`ret = -1` with the errno on failure. Identical behavior gives identical
lines.

## Usage — host (Linux vs Linux, and comparator self-test)

```sh
tools/difftest/check.sh                 # self-test: 0 divergences + buggy caught
tools/difftest/run.sh 7 400 linux buggy # explicit adapters, prints first divergence
```

## Usage — lane C / lane Z (component)

Link an object that defines `difftest_component_adapter()` (copy
`component_adapter_example.c`) and replay with `--adapter component`:

```sh
cc -std=c11 -O2 -o /tmp/replay tools/difftest/replay.c \
   tools/difftest/linux_adapter.c tools/difftest/buggy_adapter.c \
   my-component-adapter.c
tools/difftest/run.sh 7 400 linux component
# or via env:
DIFTTEST_COMPONENT_OBJ=my-component-adapter.o tools/difftest/run.sh 7 400 linux component
```

If the component only runs under the verifier inside a KVM guest, run the
guest side in that guest and diff the logs there:

```sh
DIFTTEST_GUEST_STATIC=1 DIFTTEST_COMPONENT_OBJ=my-obj.o \
  tools/difftest/kvm-run.sh 7 400
```

`kvm-run.sh` builds the same binaries, boots a real KVM guest (the pinned
eBPFOS kernel by default; override with `DIFTTEST_KERNEL`), replays the trace
in the guest, and diffs the guest log against the host `linux` log line for
line. Exit status 0 = zero divergences.

## Evidence

- `results/d-difftest-20261001/host-selftest.log` — linux vs linux: 0
  divergences; linux vs buggy: caught at line 1.
- `results/d-difftest-20261001/kvm.log` — real KVM guest: guest linux log vs
  host linux log, 0 divergences.
