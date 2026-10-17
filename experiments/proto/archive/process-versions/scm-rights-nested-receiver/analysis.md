# Reader ownership extends through a queued receiver socket

The measured run is
[`results/px1-scm-rights-nested-receiver-20261010a/`](../../../../../results/px1-scm-rights-nested-receiver-20261010a).
Its adjacent [CSV](measurements.csv) contains 32 observed cases, 64 columns,
6,388 bytes and LF line endings. Eleven repeated `run_*` columns contain
the single module summary; do not sum them. `extract.py` parses complete
console output, checks the recorded cases and totals, and extracts actual data.

The existing native kernel image ran in QEMU 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`) with KVM, four vCPUs and 512 MiB memory.
The guest identified Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
`SMP PREEMPT_DYNAMIC`, built October 3 with GCC
`Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. This experiment built only
its native C module and static C++17 client using the recorded host compiler
versions. No eBPF, verifier admission or component replacement was executed.

Each case creates one ring and one linear 64-byte pipe-like object, with
different field positions and file-operation tables. Task name selects
creation only. Both reader files are passed to an inner Unix datagram
receiver. Their source descriptors close, with `EBADF` checks, followed by
the inner sender. The inner receiver is then passed to an outer Unix
datagram receiver. Its sole source descriptor (9) closes and returns `EBADF`
on inspection; the outer sender also closes. The task selector changes.
The only remaining route to either reader file is:

`outer receiver descriptor → outer message → inner receiver socket → inner message → reader files`

Companion writers remain open for inspection of each object allocation.
They do not retain the reader endpoint file: the module's reader-presence
field changes when that file's final release runs. It is not a numeric file
reference count. The control and writer descriptors also retain native module
code, so the experiment does not isolate the reader files' code pins.

The matrix is two reader send orders, four actions and four repeats: 32 cases,
64 objects. Both readers remain present immediately after the inner receiver
descriptor closes and throughout the imposed 30 ms hold (30.101–30.908 ms).
These inspections find no reader entries, active bodies, waits, queued object
payload bytes or interrupts. Both messages' tag bytes are distinct from
the objects' payload queues. The outer receiver reports `POLLIN`.

Each action has eight cases across both send orders:

| Action | Disposal | Readers after outer action | Outer action min–max (µs) | Inner operation min–max (µs) |
|---:|---|---|---:|---:|
| 0 | recover socket, receive both readers | 1 / 1 | 16.130–326.880 | receive 2.230–3.580 |
| 1 | consume outer message without ancillary space | 0 / 0 | 28.720–91.320 | absent |
| 2 | close outer receiver with message queued | 0 / 0 | 28.140–42.260 | absent |
| 3 | recover socket, close it with inner message queued | 1 / 1 | 11.140–26.220 | close 4.920–8.300 |

Actions 0 and 3 install receiver descriptor 4 with `FD_CLOEXEC`; `SO_TYPE`
reports `SOCK_DGRAM` (2), and `POLLIN` confirms its inner message remains
available. The outer queue is consumed, verified by a nonblocking receive
returning `EAGAIN` (11), and its now-empty receiver closes before inner
operations. Action 0 receives two reader descriptors (6 and 8), each with
`FD_CLOEXEC` and its original view, then closes the recovered inner socket.
The installed readers still remain present and each reads a checked 32-byte
payload from its companion writer. There are 16 reads and writes, 512 compared
bytes and no mismatch or wrong-layout access. No read sleeps or is interrupted.
Reader closes finally remove both files.

Action 1 returns the outer tag byte with `MSG_CTRUNC` and no installed socket;
both nested reader files have already released before the outer receiver
closes. Action 2 releases both by closing the outer receiver's queued socket
owner. Action 3 releases both when the recovered inner socket closes, without
entering their read methods. These observations show destruction proceeding
through the ownership chain, rather than a leak after the receiver descriptor
disappears.

The client records the first reader-presence snapshots after final disposal,
with a one-second observation bound if deferred release remains. All 32 first
snapshots are already 0 / 0 and `release_poll_count=0`; no release wait occurs.
`release_observed_ns` (0.180–0.450 µs) measures only the loop decision using
those snapshots and its clock reads. It is not reader-release latency or the
cost of traversing the chain. Actual disposal syscalls are measured separately.
Reads take 0.440–1.690 µs; first reader closes 1.420–2.130 µs and second
reader closes 0.620–6.860 µs. Closing the empty recovered inner socket in
action 0 takes 1.710–3.310 µs.

Timings use guest `CLOCK_MONOTONIC` around syscalls, including native kernel
cleanup performed before returning to the caller. They are not isolated
reference-count costs or guarantees under load. Case 0's 326.880 µs outer
receive and case 22's 30.908 ms hold are retained without assigning a cause.
The guest selects `kvm-clock`, reports the normal out-of-tree module taint
and a CPU 3 watchdog read timeout, with no client failure, `WARNING`, `Oops`
or kernel BUG.

That exact clock diagnostic splits row 28 inside the `inner_ns` field name
between `inne` and its existing continuation `r_ns=0 ...`. The extractor
removes only the timestamped `clocksource: Watchdog remote CPU 3 read timed out`
message from a parsing view and rejoins the recorded fragments. Raw bytes
remain unchanged; no cells are supplied from expectations. The filtered
`summary.txt.gz` omits the continuation, so extraction uses `console.log.gz`.

For action 2, `outer_bytes=-1` and zero outer flags/count describe an omitted
receive. For actions 1–3, `inner_bytes=-1` and zero inner flags/count/time
describe an omitted inner receive. Absent descriptors/flags are -1, views
and socket type are 0, and absent read/close timings are 0. These values are
not observed receive errors, EOF or zero-cost operations.

Every final inspection has zero reader presence, active bodies, waits,
queued object bytes and interrupts, with clean release snapshots. Closing
companion writers frees all 64 allocations. Module totals are `created=64
freed=64 live=0 wrong_layout=0 reads=16 writes=16 sleeping_reads=0 entries=16
interrupted_waits=0 reader_releases=64 dirty_releases=0`. Client and shell
report success and module unload completes.

The local source explains the chain:
[`scm_fp_copy` in `kernel/net/core/scm.c`](../../../../../kernel/net/core/scm.c)
acquires file references from descriptors, including Unix socket files.
[`unix_attach_fds` in `kernel/net/unix/af_unix.c`](../../../../../kernel/net/unix/af_unix.c)
moves that ownership into the message. Final socket release discards its
receive queue, whose packet destructor drops passed-file references. An
outer message therefore retains the socket that retains an inner message's
reader files. A component ledger needs these ownership edges through
intermediate kernel objects. This bounded, acyclic test does not cover
ownership cycles, collector behavior, concurrent sends or code replacement.

Compressed raw comprises `console.log.gz`, `build.log.gz` (empty successful
build output), `summary.txt.gz`, actual tool versions in `compiler-qemu.txt.gz`,
derived grouped ranges in `statistics.json.gz`, and `commands.json`.
The existing image was read in place and temporary module, client and
initramfs builds removed. No whole-image batch ran; raw remains untracked.
