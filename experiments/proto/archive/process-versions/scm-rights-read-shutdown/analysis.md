# Socket shutdown and queued file destruction are separate events

The measured run is
[`results/px1-scm-rights-read-shutdown-20261010a/`](../../../../../results/px1-scm-rights-read-shutdown-20261010a).
Its adjacent [CSV](measurements.csv) contains 36 observed cases, 55 columns
and 6,011 bytes with LF line endings. Eleven repeated `run_*` columns contain
the single module summary; do not sum them. The extractor parses the complete
console and validates observed fields and aggregate counts.

The existing native kernel ran in QEMU 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`) with KVM, four vCPUs and 512 MiB memory.
The guest identified Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
`SMP PREEMPT_DYNAMIC`, built October 3 using GCC
`Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. This run built only this
native C module and static C++17 client with the recorded host compilers.
No eBPF, verifier admission or component replacement was executed.

Every case creates one ring and one linear 64-byte pipe-like allocation,
with different field positions and file-operation tables. Task name selects
creation only. A Unix datagram transfers both reader files into the peer's
receive queue. The client closes both source descriptors (checking `EBADF`)
and sender, then changes the task selector. Companion writers remain open
for inspection. Reader presence means the final reader-file release has not
run, rather than a numeric reference count.

The matrix is two send orders, shutdown or no shutdown, three disposal
actions and three repeats: 36 cases, 72 objects. In the 18 shutdown cases
the client calls `shutdown(SHUT_RD)` on the receiver and measures only that
syscall. Both readers remain present immediately afterwards and through
the imposed 30 ms hold. These inspections find zero read entries, active
bodies, waiters, registered waits, object payload bytes and interrupts.
The socket's queued datagram byte is distinct from the objects' payload queues.

Actions are 0 = receive with ancillary space for both files; 1 = receive
without ancillary space; 2 = close the receiving socket with its message
still queued. Each table row pools both send orders, six cases per row:

| Read shutdown | Action | Installed readers | Reader presence after action | Action min–max (µs) |
|---|---|---:|---|---:|
| no | receive both | 2 | 1 / 1 | 7.160–22.770 |
| no | receive without ancillary | 0 | 0 / 0 | 5.410–98.330 |
| no | close socket | 0 | 0 / 0 | 7.920–34.970 |
| yes | receive both | 2 | 1 / 1 | 4.300–23.160 |
| yes | receive without ancillary | 0 | 0 / 0 | 5.040–25.880 |
| yes | close socket | 0 | 0 / 0 | 6.970–62.620 |

Shutdown takes 0.570–1.560 µs. Hold durations are 30.102–30.187 ms.
Full receives return the checked byte plus two descriptors (4 and 6), each
with `FD_CLOEXEC` and its original object's view. Receives without ancillary
space return the byte and `MSG_CTRUNC`, with no installed descriptor. Both
forms consume the queued message, including after read shutdown. Full cases
perform 24 checked 32-byte reads and writes, 768 compared bytes, no payload
mismatches or wrong-layout accesses. Reads neither sleep nor get interrupted.
Only those cases enter the reader methods, once per object.

Before disposal, `poll` requesting `POLLIN` reports 1 in all cases. After
either receive, unchanged sockets report no events; shutdown sockets still
report `POLLIN` (1). Nevertheless the next nonblocking datagram receive
returns -1 with `EAGAIN` (11) in all 24 receiving cases. Thus shutdown
readiness is not evidence of a remaining message or successful nonblocking
receive. Blocking receive behavior was not measured.

The CSV uses `shutdown=0` for the unchanged control and `shutdown=1` for
`SHUT_RD`; zero `shutdown_ns` means no shutdown call. For action 2,
`received_bytes=-1`, `empty_bytes=-2` and `after_action_poll=0` describe
operations omitted because the receiver already closed, rather than observed
receive errors or empty-socket readiness. Absent reads and installed closes
likewise have zero byte/time values and descriptor -1, view 0.

Reader closes in full cases take 1.620–55.110 µs for the first and
0.470–1.300 µs for the second; reads take 0.450–1.510 µs. Timings use guest
`CLOCK_MONOTONIC` around syscalls and are not isolated reference-count costs.
Case 4's 98.330 µs receive and case 2's 55.110 µs first close are retained
without assigning a cause. The guest selects `kvm-clock` and reports the
normal out-of-tree module taint, with no client failure, `WARNING`, `Oops`
or kernel BUG.

An input-device message splits row 4 between `befor` and the existing
continuation `e_poll=1 ...`. The extractor removes only the exact timestamped
`input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3`
message from a parsing view, joining the original fragments. It preserves
raw bytes and invents no cells. The filtered `summary.txt.gz` omits the
continuation; the CSV comes from complete `console.log.gz` instead.

Every final inspection has zero reader presence, active bodies, waits,
queued bytes and interrupts, with clean release snapshots. Closing the
companion writers frees all 72 allocations. Module totals are `created=72
freed=72 live=0 wrong_layout=0 reads=24 writes=24 sleeping_reads=0 entries=24
interrupted_waits=0 reader_releases=72 dirty_releases=0`. Client and shell
report success and module unload completes. Writers and control also pin
native code; this does not isolate a queued file's module pin or establish
actual retirement of replaced code.

The local source matches the observation:
[`unix_shutdown` in `kernel/net/unix/af_unix.c`](../../../../../kernel/net/unix/af_unix.c)
sets shutdown state and wakes state waiters without purging the queue.
`__unix_dgram_recvmsg` tries the queued packet before the empty-queue path;
`unix_dgram_poll` marks receive shutdown readable independently of queue
contents. In contrast, `unix_release_sock` dequeues packets and drops their
passed file references through the packet destructor. The nonblocking empty
path in [`kernel/net/core/datagram.c`](../../../../../kernel/net/core/datagram.c)
returns `EAGAIN`; this Unix receive path's explicit nonblocking EOF conversion
applies to sequence-packet sockets, not this datagram setup. Queue ownership
must therefore remain in the runtime ledger after read shutdown. This bounded
test does not cover other socket types, blocking waits, incoming concurrent
sends, duplicated socket descriptors or code replacement.

Compressed raw evidence comprises `console.log.gz`, `build.log.gz` (empty
successful build output), `summary.txt.gz`, actual tool versions in
`compiler-qemu.txt.gz`, derived grouped ranges in `statistics.json.gz`, and
`commands.json`. The existing image was read in place and temporary module,
client and initramfs builds removed. No whole-image batch ran; raw is retained.
