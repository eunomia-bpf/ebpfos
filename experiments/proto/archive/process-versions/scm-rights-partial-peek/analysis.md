# Queued owners survive partial MSG_PEEK installation

The measured run is
[`results/px1-scm-rights-partial-peek-20261010a/`](../../../../../results/px1-scm-rights-partial-peek-20261010a).
The adjacent [CSV](measurements.csv) contains 36 observed cases, 68 columns
and 8,150 bytes with LF line endings. Eleven repeated `run_*` columns contain
the same single module summary; do not sum them. The extractor validates
actual console fields and module counts, rather than inserting expected data.

The existing native Linux image ran in QEMU 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`), KVM, four vCPUs and 512 MiB guest memory.
The guest identified Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
`SMP PREEMPT_DYNAMIC`, built October 3 with GCC
`Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. This experiment built only
its native C module and static C++17 client with the recorded host compiler
versions. No eBPF, verifier admission or component replacement was executed.

Each case creates one ring and one linear 64-byte pipe-like allocation, with
different layouts and operation tables. Task name selects creation only.
The client sends both reader files in an `SCM_RIGHTS` datagram, closes the
source descriptors (checking `EBADF`), closes the sender and changes the
task selector. Companion writer descriptors permit inspection of each
allocation after its reader file is released. Reader presence records whether
that file's final release ran; it is not a reference count.

The client saves the descriptor limit, lowers only its soft limit to 32,
then opens `/dev/null` until `EMFILE` (24). All cases filled 25 slots, with
seven existing descriptors for standard I/O, control, writers and receiver.
It frees exactly zero, one or two fillers before `MSG_PEEK|MSG_CMSG_CLOEXEC`.
The ancillary buffer is always 24 bytes, sufficient for both files. After
the peek it restores the saved soft limit, closes remaining fillers, checks
socket readability and reader presence, closes every installed peek copy,
then holds the queue for 30 ms. Both reader files remain present, with zero
entries, active bodies, waits, queued object bytes and interrupts throughout
these inspections. The datagram's byte is separate from the pipe-like objects'
payload queues.

There are six cases in every row below. The peek installs exactly the available
prefix, but every later consuming receive installs both files without truncation.

| First / second object | Peek free slots | Peek installs | Peek `MSG_CTRUNC` | Peek min–max (µs) | Later receive min–max (µs) |
|---|---:|---:|---:|---:|---:|
| ring / linear | 0 | 0 | 1 | 1.570–131.850 | 12.710–151.780 |
| ring / linear | 1 | 1 | 1 | 3.670–9,401.280 | 11.180–858.260 |
| ring / linear | 2 | 2 | 0 | 4.620–1,697.610 | 5.160–202.740 |
| linear / ring | 0 | 0 | 1 | 1.280–7.490 | 5.110–23.070 |
| linear / ring | 1 | 1 | 1 | 2.390–5.740 | 6.190–17.540 |
| linear / ring | 2 | 2 | 0 | 1.540–2.950 | 4.280–7.100 |

Both peek and consuming receive return the checked data byte. Peeks leave
`POLLIN` asserted; after consuming, a nonblocking receive returns `EAGAIN`
(11). Every installed descriptor has `FD_CLOEXEC` and the original object's
view. Peek and later receive use descriptor numbers 4 and 6 when both fit;
these numbers can be reused after the peek copies close. Numeric equality
does not establish file identity. Distinct object methods and checked payloads
establish correct dispatch in this setup.

Across the run, peeks install 36 descriptors and consuming receives install
72. Closing the peek copies takes 0.350–0.970 µs, including both closes when
two copies exist. Zero-copy cases record zero for this absent operation.
The queued files remain present during every imposed hold, observed at
30.095–72.992 ms. Each consuming descriptor then reads its corresponding
checked 32-byte payload: 72 reads and writes, 2,304 compared bytes, zero
mismatches and zero wrong-layout accesses. No read sleeps or is interrupted.
Closing the first consumed reader releases only that file (presence 0 / 1);
closing the second leaves both absent. All final inspections and release
snapshots show no active calls or registered waits.

Reads take 0.400–95.460 µs, first consumed closes 1.610–268.510 µs and second
closes 0.440–43.910 µs. Timings use guest `CLOCK_MONOTONIC` around syscalls;
the hold includes scheduling, and these measurements are not isolated file
reference costs. Large observations are retained rather than discarded or
assigned a cause: case 6 has the 9,401.280 µs peek and 43.910 µs second close;
case 9 has the 858.260 µs receive and 72.992 ms hold; case 13 has the
95.460 µs read; case 7 has the 268.510 µs first close.
The guest selects `kvm-clock`, reports a CPU 2 watchdog
read timeout before module loading and the normal out-of-tree module taint.
There is no client failure, `WARNING`, `Oops` or kernel BUG.

The module's complete timestamped final summary interleaves row 35 between
`peek_ns=15` and the existing continuation `40 peek_readable=1 ...`.
The extractor first parses and checks that complete summary. In a parsing
view only, it removes the exact timestamped summary message and rejoins the
already-recorded client fragments, recovering `peek_ns=1540`. Raw bytes stay
unchanged. The filtered `summary.txt.gz` omits that continuation; the CSV
therefore comes from the complete `console.log.gz`.

The single module summary is `created=72 freed=72 live=0 wrong_layout=0
reads=72 writes=72 sleeping_reads=0 entries=72 interrupted_waits=0
reader_releases=72 dirty_releases=0`. The client and shell succeed and module
unload completes after all descriptors close. Companion writers and control
also pin native code, so this does not isolate the queued files' module pins
or demonstrate actual retirement of replaced code.

The source explains why truncation differs from a consuming receive:
[`unix_peek_fds` in `kernel/net/unix/af_unix.c`](../../../../../kernel/net/unix/af_unix.c)
duplicates the message's file list instead of detaching it.
[`scm_fp_dup` in `kernel/net/core/scm.c`](../../../../../kernel/net/core/scm.c)
takes a reference to every file; `scm_detach_fds` installs a prefix and destroys
that temporary list even when installation is truncated. The original queued
list survives, making both files available later. Runtime ownership accounting
must distinguish queued references, temporary peek references and installed
descriptors. This bounded test does not establish behavior for failed list
allocation, user-memory faults, other socket types or concurrent receivers.

Raw files are compressed `console.log.gz`, `build.log.gz` (empty successful
build output), `summary.txt.gz`, `compiler-qemu.txt.gz` and derived grouped
ranges in `statistics.json.gz`, plus `commands.json`. The existing image was
read in place; temporary module, client and initramfs builds were removed.
No whole-image batch ran; compressed evidence is retained and untracked.
