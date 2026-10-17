# Partial descriptor installation and file ownership

The measured run is
[`results/px1-scm-rights-partial-install-20261010a/`](../../../../../results/px1-scm-rights-partial-install-20261010a).
Its adjacent [CSV](measurements.csv) contains 36 observed cases, 51 columns,
5,772 bytes and LF line endings. Eleven `run_*` columns repeat the single
module total in each row; do not sum them. `extract.py` parses the complete
compressed console, validates the recorded fields and writes the CSV. Every
row was intact; no console repair was needed.

The existing native kernel image ran under QEMU 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`), KVM, four host CPUs and 512 MiB guest memory.
The guest identified Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
`SMP PREEMPT_DYNAMIC`, built October 3 with GCC
`Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. This run built only this
native C module and its static C++17 client using those host compiler versions.
There is no eBPF program, verifier admission or replacement in this experiment.

Each case creates two separate 64-byte pipe-like allocations: one ring and
one linear, with different field positions and file-operation tables. The
task's name selects creation only. Sending both readers in an `SCM_RIGHTS`
datagram establishes queued file references. The client closes both source
descriptors, checks `EBADF`, closes the sender and changes the task selector.
Both reader endpoints remain present without any calls in flight.

The single-threaded client saves its descriptor limit, sets only its soft
limit to 32 and opens `/dev/null` until `EMFILE` (24). All cases filled 25
slots; existing standard descriptors, control, two writers and receiver use
the other seven. It frees zero, one or two filler descriptors immediately
before `recvmsg`. The 24-byte ancillary buffer can hold both integers. Thus
this experiment varies descriptor capacity rather than ancillary capacity.
It restores the saved soft limit immediately after receiving and closes only
the filler descriptors still open, avoiding accidental closure of reused
numbers. Restore and cleanup do not undo installed files.

There are six cases per send order and free-slot count:

| First / second object | Free slots | Installed files | Reader presence after receive | `MSG_CTRUNC` | `recvmsg` min–max (µs) |
|---|---:|---:|---|---:|---:|
| ring / linear | 0 | 0 | 0 / 0 | 1 | 4.760–297.030 |
| ring / linear | 1 | 1 | 1 / 0 | 1 | 5.880–10.550 |
| ring / linear | 2 | 2 | 1 / 1 | 0 | 7.360–10.770 |
| linear / ring | 0 | 0 | 0 / 0 | 1 | 9.590–13.730 |
| linear / ring | 1 | 1 | 1 / 0 | 1 | 8.320–15.180 |
| linear / ring | 2 | 2 | 1 / 1 | 0 | 7.400–12.500 |

Every receive returned the checked data byte. A following nonblocking receive
returned `EAGAIN` (11), showing the datagram was consumed even when installation
was truncated. Installed descriptors were 4 and, when both fit, 6; each had
`FD_CLOEXEC` and the original object's view. Zero-slot cases had no control
message; one-slot cases returned a one-integer control message. The output
flags were 1073741832 for truncation and 1073741824 otherwise.

Each installed reader consumed a distinct checked 32-byte payload written
through its companion writer: 36 successful reads and writes, 1,152 compared
bytes, zero payload mismatches and zero wrong-layout accesses. No read slept
or was interrupted. Both objects are inspected before calls enter; only
installed readers are present. Installed owners remain present through the
30 ms hold (observed 30.139–30.700 ms) and disappear after their closes.
Reader presence means the endpoint's final file-release callback has not run;
it is not a numeric file-reference count.

Data reads took 0.450–1.260 µs. Closing the first installed descriptor took
4.130–11.370 µs; closing the second, when present, took 0.470–1.450 µs. These
are elapsed syscall times from guest `CLOCK_MONOTONIC`, rather than isolated
reference-count costs. Case 0's 297.030 µs receive is retained without assigning
a cause. The guest used `kvm-clock`; the console reported the normal out-of-tree
module taint and no `WARNING`, `Oops`, kernel BUG or client failure.

All final inspections found zero reader presence, active calls, waiters,
registered waits, queued bytes and interrupts, with exactly one read entry
per installed reader and clean release snapshots. After companion writers
closed, module totals were `created=72 freed=72 live=0 wrong_layout=0 reads=36
writes=36 sleeping_reads=0 entries=36 interrupted_waits=0 reader_releases=72
dirty_releases=0`. Client and shell reported success and module unload completed.
Writers and the control descriptor also pin native module code, so this setup
does not isolate a queued reader's code pin or measure actual code retirement.

The local source explains the result: `scm_detach_fds` in
[`kernel/net/core/scm.c`](../../../../../kernel/net/core/scm.c) installs files in
order and breaks on the first error. It reports the successful prefix, sets
`MSG_CTRUNC` when fewer files fit, then destroys the entire temporary list.
[`receive_fd` in `kernel/fs/file.c`](../../../../../kernel/fs/file.c) acquires a
separate reference for each installed descriptor. The already-published
prefix survives destruction of the message's references. A runtime effect
ledger must record these individual owners rather than treat the receive as
an all-or-nothing transfer. This bounded observation is not a proof for other
socket types, security-policy failures, user-memory faults or concurrent
descriptor-table modifications.

Raw evidence remains compressed: `console.log.gz`, `build.log.gz` (empty
successful build output), `summary.txt.gz`, actual tool versions in
`compiler-qemu.txt.gz`, derived grouped ranges in `statistics.json.gz`, and
`commands.json`. The runner read the existing kernel image in place, removed
its temporary module/client/initramfs builds and ran no whole-image batch.
