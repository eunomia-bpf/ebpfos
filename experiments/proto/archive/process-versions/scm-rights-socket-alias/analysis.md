# Descriptor aliases retain a socket's queued file owners

The measured run is
[`results/px1-scm-rights-socket-alias-20261010a/`](../../../../../results/px1-scm-rights-socket-alias-20261010a).
The adjacent [CSV](measurements.csv) contains 36 observed cases, 64 columns,
6,910 bytes and LF line endings. Eleven repeated `run_*` columns record the
single module summary; do not sum them. The extractor validates actual
console fields, case order and totals. Every row is intact; no console repair
was needed.

The existing native kernel image ran in QEMU 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`) using KVM, four vCPUs and 512 MiB memory.
The guest identified Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
`SMP PREEMPT_DYNAMIC`, built October 3 with GCC
`Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. This experiment built only
its native C module and static C++17 client with the recorded host compilers.
It executed no eBPF, verifier admission or component replacement.

Every case creates one ring and one linear 64-byte pipe-like allocation,
with different field positions and operation tables. Task name selects
creation only. The client creates a Unix datagram socket pair and duplicates
the receiver descriptor with `F_DUPFD_CLOEXEC`. Both receiver descriptors
have `FD_CLOEXEC`. It sends both reader files in one message, closes the
source descriptors (checking `EBADF`) and sender, and changes the task selector.
Companion writers remain open for inspection of each allocation. Reader
presence records whether its final reader-file release has run, rather than
a numeric reference count.

The matrix is two send orders, closing the original or duplicate receiver
first, three disposal actions and three repeats: 36 cases, 72 objects.
Both receiver descriptors initially report `POLLIN`. Closing the selected
descriptor returns success and a following `F_GETFD` returns `EBADF` (9).
The surviving descriptor still has `FD_CLOEXEC`, reports `POLLIN`, and retains
both reader files through the imposed 30 ms hold. All these reader inspections
show zero entries, active bodies, waiters, registered waits, object payload
bytes and interrupts. The datagram byte is distinct from the pipe-like
objects' payload queues.

`close_duplicate=0` closes original descriptor 9 and uses duplicate 10;
`close_duplicate=1` closes duplicate 10 and uses original 9. Actions are
0 = receive with ancillary space for both files; 1 = receive without ancillary
space; 2 = close the last receiver descriptor with the message queued.
Each table row pools both send orders, six cases per row:

| First descriptor closed | Action on remaining descriptor | First socket close min–max (µs) | Action min–max (µs) | Reader presence after action |
|---|---|---:|---:|---|
| original | receive both | 0.430–0.680 | 3.900–15.050 | 1 / 1 |
| original | receive without ancillary | 0.440–0.500 | 5.470–24.010 | 0 / 0 |
| original | close | 0.450–0.580 | 7.180–27.070 | 0 / 0 |
| duplicate | receive both | 0.430–0.480 | 4.650–11.010 | 1 / 1 |
| duplicate | receive without ancillary | 0.390–0.480 | 8.000–30.610 | 0 / 0 |
| duplicate | close | 0.440–0.590 | 6.950–33.560 | 0 / 0 |

Hold durations are 30.085–30.179 ms. Full receives return the checked data
byte and two descriptors (4 and 6), each with `FD_CLOEXEC` and its original
object's view. Receives without ancillary space return the byte and
`MSG_CTRUNC`, with no installed files; both readers release before the empty
socket closes. Last-descriptor close likewise releases both without entering
their read methods. Receiving cases leave no readiness events and the next
nonblocking receive returns -1 with `EAGAIN` (11).

Twelve full-receive cases perform 24 reads and writes, checking 768 bytes,
with no payload mismatch, wrong-layout access, sleeping read or interrupted
wait. Each installed file enters once and releases after its read completes
and descriptor closes. Reads take 0.430–1.020 µs, first reader closes
1.550–5.740 µs and second reader closes 0.460–0.690 µs. These are elapsed
syscall times measured with guest `CLOCK_MONOTONIC`, rather than isolated
reference-count costs or guarantees under load. All observations are retained.
The guest selects `kvm-clock` and reports normal out-of-tree module taint,
with no client failure, `WARNING`, `Oops` or kernel BUG.

For action 2, `received_bytes=-1`, `empty_bytes=-2` and `after_action_poll=0`
describe operations omitted after receiver close, rather than observed
receive errors or empty-socket readiness. Absent reads and installed-reader
closes have zero byte/time values; absent installed descriptors use -1 and
view 0. Closed-descriptor `EBADF` is checked before a receive could reuse a
descriptor number.

Every final inspection finds zero reader presence, active bodies, waits,
queued bytes and interrupts, with clean release snapshots. Closing companion
writers frees all 72 objects. Module totals are `created=72 freed=72 live=0
wrong_layout=0 reads=24 writes=24 sleeping_reads=0 entries=24 interrupted_waits=0
reader_releases=72 dirty_releases=0`. Client and shell report success and
module unload completes. Writers and control also retain native module code;
this does not isolate queued readers' code pins or demonstrate retirement of
replaced code.

The local source explains the ownership:
[`f_dupfd` in `kernel/fs/file.c`](../../../../../kernel/fs/file.c) takes another
reference to the same file and installs it in a new descriptor slot.
The socket file's final release calls
[`sock_close` / `__sock_release` in `kernel/net/socket.c`](../../../../../kernel/net/socket.c).
[`unix_release_sock` in `kernel/net/unix/af_unix.c`](../../../../../kernel/net/unix/af_unix.c)
discards queued packets, releasing passed files in the packet destructor.
Closing one descriptor while its alias survives does not reach that socket
destruction. A component ledger needs the socket file's lifetime and queued
ownership edges, not just the descriptor that originally registered them.
This bounded single-process test does not cover concurrent aliases, socket
references held by other kernel mechanisms, cycles or code replacement.

Compressed raw evidence comprises `console.log.gz`, `build.log.gz` (empty
successful build output), `summary.txt.gz`, actual tool versions in
`compiler-qemu.txt.gz`, derived grouped ranges in `statistics.json.gz`, and
`commands.json`. The existing image was read in place; temporary module,
client and initramfs builds were removed. No whole-image batch ran. Raw
evidence is retained and untracked.
