# File ownership in queued SCM_RIGHTS messages

Raw is [`results/px1-scm-rights-queued-file-20261010a/`](../../../../../results/px1-scm-rights-queued-file-20261010a).
The complete `console.log.gz` supplies the [adjacent CSV](measurements.csv):
36 cases, 50 columns, 5,849 bytes. Each row repeats eleven `run_*` module totals;
these describe one run and must not be summed across rows. `extract.py` parses
observed fields and totals and checks ownership, receive, payload and cleanup
verdicts. All rows were intact; no fragment repair or inferred cells were needed.

## What ran

The existing native diagnostic kernel image was read in place using KVM,
four vCPUs, `-cpu host` and 512 MiB. Guest identity was Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
built October 3 2026 23:25:12 UTC with GCC Ubuntu
`13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Host GCC/G++ were 13.3.0 of the same
package; QEMU was 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.18`). The module uses the
existing kernel build; client is static C++17. `commands.json` records the
invocation and `compiler-qemu.txt.gz` retains actual tool output. The successful
`make -s` build log decompresses to an empty stream.

The module reuses the preceding pipe probes' bounded 64-byte ring/linear
objects, distinct layouts and methods, wait diagnostics and final reader-release
observations. Task names select creation only; they are diagnostic selectors,
not implemented kernel views. The client is single-threaded: no processes or
extra reader aliases are created. Each case creates one object and an
`AF_UNIX`/`SOCK_DGRAM` socket pair, sends its reader in one `SCM_RIGHTS` control
message accompanying one tagged byte, then closes the reader descriptor.
`F_GETFD` confirms `EBADF`. The client selects the opposite creation policy,
closes the sending socket, confirms the receiver remains readable, sleeps
30 ms and inspects the object through its writer. It again checks that the
original reader descriptor is absent.

Three terminal actions use six repeats per layout: action 0 receives with
ancillary space, action 1 receives without it, and action 2 closes the receiving
socket with the message queued. Receives use `MSG_CMSG_CLOEXEC`. Only action 0
prefills the object with 32 tagged bytes, verifies the received reader's original
layout/method and payload, then closes that reader. Each case inspects final
reader release before closing the companion writer and freeing the allocation.

## Measured result

All 36 cases passed. After reader close, sender close and the imposed hold,
reader-file presence remained one and the socket had a readable queued message.
No object had any read entry, active read body or registered waiter during this
period. The original reader descriptor returned errno 9 (`EBADF`) both times.

Action 0 received one tagged byte and one reader descriptor in twelve cases.
The new descriptor had `FD_CLOEXEC`, retained the original object layout under
the opposite task selector, and read 32 matching bytes through the original
method. All 384 object bytes were compared without mismatch. Queue removal
left reader-file presence one until the received descriptor was closed.

Action 1 received one tagged byte, no descriptor and `MSG_CTRUNC` in twelve
cases; reader release was observed immediately after that receive, before
receiver close. Action 2 discarded the queue on receiver close and also left
reader presence zero in twelve cases. All final releases recorded zero active
bodies, waiters and wait-queue entries. No interrupted waits occurred.

| Object | Terminal action | Terminal call, us | Received-reader close, us |
|---|---|---:|---:|
| Ring | Receive descriptor | 12.780–775.330 | 6.030–8.840 |
| Ring | Receive without ancillary space | 14.570–24.270 | not called |
| Ring | Close receiving socket | 28.330–38.660 | not called |
| Linear | Receive descriptor | 13.760–57.450 | 6.250–8.370 |
| Linear | Receive without ancillary space | 19.160–75.820 | not called |
| Linear | Close receiving socket | 25.600–79.850 | not called |

Times use guest `CLOCK_MONOTONIC`. Terminal-call time covers `recvmsg` or
receiver close, including receive setup or returned-flag capture in its timing
interval; it is not a component switching cost. Send calls took
5.280–829.720 us; source reader close took 0.420–1.130 us; sender close took
1.580–127.600 us. The imposed sleep took 30.116–32.463 ms. Source-close start
to final release inspection took 30.172–32.571 ms, including sender close,
the hold, terminal action, optional read/reader close, receiver cleanup and
ioctl. It does not timestamp the release callback itself. Prefilled object
reads took 0.850–1.610 us.

Case 0's 829.720 us send, 127.600 us sender close and 775.330 us receive remain
in the CSV, as do case 20's 32.463 ms hold and 32.571 ms release-observation
interval. Their causes were not measured. `statistics.json.gz` retains the
derived ranges. Sentinel `recv_bytes=-1` for action 2 means no receive was
called, not a failed receive. Absent fd/view and zero data/timing fields in
discard cases mean no reader was installed or read, not an EOF return.
Actual receive flags were 1073741824 (the requested `MSG_CMSG_CLOEXEC`) or
1073741832 (also `MSG_CTRUNC`); received fd flags were one.

Module totals: created=36, freed=36, live=0, wrong_layout=0, reads=12,
writes=12, sleeping_reads=0, entries=12, interrupted_waits=0,
reader_releases=36, dirty_releases=0. Client, shell and module unload succeeded.
Guest selected `kvm-clock` and reported a clock-watchdog remote CPU 1 read
timeout before module loading; the normal out-of-tree module taint appeared.
No `WARNING:`, Oops, kernel BUG or probe failure appeared. No causal link between
the clock diagnostic and timing outliers was measured.

## What it teaches and limits

A socket message owns a file independently of installed descriptors and active
calls. Sender close does not remove the receiving queue's reference. A complete
receive transfers ownership to an installed descriptor; truncation or queue
discard releases it instead. Retirement based only on descriptor or active-call
counts would miss this owner.

`readers` measures endpoint-file presence until final release, not reference
count. The companion writer retains the allocation and, together with the
control descriptor, also pins native module code during inspection. This
therefore observes file lifetime, not an isolated attempt to unload code while
only the queued reader remains. No cross-process transfer, Unix-socket reference
cycle, garbage-collection cycle, stream socket, eBPF execution, actual code
replacement or global retirement proof is established here.

Raw console, summary, build log, tool versions and statistics remain compressed
and untracked. Temporary module build, client and initramfs were removed.
No canonical IR/BTF/image was copied and no whole-image batch ran.
