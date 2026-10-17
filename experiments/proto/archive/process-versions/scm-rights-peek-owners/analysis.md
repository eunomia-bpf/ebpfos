# File references installed by repeated SCM_RIGHTS peeks

Raw is [`results/px1-scm-rights-peek-owners-20261010a/`](../../../../../results/px1-scm-rights-peek-owners-20261010a).
The complete `console.log.gz` supplies the [adjacent CSV](measurements.csv):
36 cases, 61 columns, 7,192 bytes. Each row repeats eleven `run_*` module totals;
these describe one run and must not be summed across rows. `extract.py` parses
observed fields and totals and checks ownership, queue, payload and cleanup
verdicts.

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

The module reuses the preceding probes' bounded 64-byte ring/linear objects,
distinct layouts/methods and reader-release observations. Task names select
creation only; they are diagnostic selectors, not implemented kernel views.
Each single-threaded case sends one reader in a tagged one-byte `SCM_RIGHTS`
datagram, closes the reader's only installed descriptor, confirms `EBADF`, closes
the sender and sets the opposite creation selector. The queued reader remains
present. It then calls `recvmsg(MSG_PEEK | MSG_CMSG_CLOEXEC)` twice.

Action 0 supplies ancillary space for both peeks, then closes the receiver.
Action 1 supplies space for both peeks, then consumes the message without
ancillary space; it confirms the emptied socket returns `EAGAIN` on a further
nonblocking receive. Action 2 peeks twice without ancillary space, then closes
the receiver. Six repeats cover each layout/action combination.

For full peeks, after queue removal the client writes two distinct 32-byte
payloads into the object and reads one through each installed descriptor.
It closes the first descriptor, inspects reader presence and inactive read/wait
state, holds the second for 30 ms, then closes it. Final reader release is
inspected through the companion writer before writer close frees the allocation.

## Results and timings

All 36 cases passed. Both peeks returned the same tagged byte and left the
receiver readable in every case. The 24 full-peek cases installed 48 descriptors,
two distinct numbers per case (4 and 6 in this run), each with `FD_CLOEXEC` and
the creator's object layout. These are separate references to the same open
file description, not independent reader objects. Their successive reads
consumed different halves of the same object payload; all 1,536 object bytes
were compared without mismatch.

Removing the queue left reader presence one in all full-peek cases, with no
read entry or active body yet. After both reads and first-descriptor close,
reader presence stayed one throughout the hold; final-descriptor close changed
it to zero. In the twelve no-space controls, both peeks reported `MSG_CTRUNC`
and installed no descriptor, but the file remained present until queue close.
The twelve consuming receives in action 1 also reported `MSG_CTRUNC`, removed
the queued owner and left both peek-installed references alive. Further receive
returned errno 11 (`EAGAIN`).

| Object | Action | First peek, us | Second peek, us | Queue removal interval, us |
|---|---|---:|---:|---:|
| Ring | Full peeks, close queue | 6.150–232.770 | 0.740–1.330 | 7.050–182.260 |
| Ring | Full peeks, consume queue | 5.040–6.280 | 0.730–0.770 | 4.430–4.820 |
| Ring | No-space peeks, close queue | 0.810–4.350 | 0.590–0.610 | 2.170–7.240 |
| Linear | Full peeks, close queue | 2.550–5.430 | 0.710–0.830 | 2.240–6.810 |
| Linear | Full peeks, consume queue | 5.530–49.630 | 0.740–0.790 | 4.990–5.550 |
| Linear | No-space peeks, close queue | 0.650–4.880 | 0.590–0.610 | 1.620–7.740 |

Times use guest `CLOCK_MONOTONIC`. Peek intervals measure the receive call.
Queue removal for action 1 includes consuming receive, its checks/ioctl/poll
and the empty-socket `EAGAIN` check; actions 0/2 measure receiver close. These
are different operation sequences, not directly comparable isolated API costs.
First descriptor close took 0.340–0.420 us; final close took 2.690–12.420 us.
Data reads took 0.370–1.050 us. The imposed hold took 30.095–30.859 ms.

Source-close start to final release inspection took 30.127–31.085 ms for full
peeks, including sender close, both peeks, queue removal, data operations,
the hold and closes. No-space controls, which do not perform data reads or
the hold, took 6.580–29.480 us. This interval observes release through ioctl;
it does not timestamp the release callback or measure component switching.
Case 3's 232.770 us first peek, case 0's 182.260 us queue close and case 2's
30.859 ms hold remain in the CSV; their causes were not measured.
`statistics.json.gz` retains derived ranges.

Absent consume/data/close/hold fields are zero in paths where those operations
were not called; they do not represent zero-time operations or EOF returns.
No-space fd fields are -1 and view fields zero because no descriptor was
installed. Returned peek flags were 1073741824, or 1073741832 when also truncated;
`MSG_PEEK` did not appear in the returned flags in this run.

Module totals: created=36, freed=36, live=0, wrong_layout=0, reads=48,
writes=48, sleeping_reads=0, entries=48, interrupted_waits=0,
reader_releases=36, dirty_releases=0. All reader releases observed zero active
bodies, waiters and registered wait entries. Client, shell and module unload
succeeded; no `WARNING:`, Oops, kernel BUG or probe failure appeared.

## Extraction and limits

Guest selected `kvm-clock`. Before module loading it detected an unstable
tracing clock and switched tracing's default to `global`. During row 12 a
clock-watchdog remote CPU 2 timeout split the output after `last_close_ns=0`.
The extractor removes only that observed message shape from a parsing view,
joining the existing row fragments. One repair was applied; no cells were
filled from expected values. Compressed raw retains the diagnostic and the
continuation omitted by the runner's filtered summary. The normal out-of-tree
module taint also appeared. No causal link between clock diagnostics and timing
outliers was measured.

Reader presence measures endpoint-file lifetime, not the number of references.
The close order and queue-removal observations distinguish the owners here.
The companion writer retains the allocation and, with the control descriptor,
pins native module code. This is a bounded single-process datagram experiment;
it does not exercise Unix-socket reference cycles, cross-process transfer,
stream sockets, eBPF execution, actual replacement or global code retirement.
Raw console, summary, build log, tool versions and statistics remain compressed
and untracked. Temporary builds, client and initramfs were removed.
No canonical IR/BTF/image was copied and no whole-image batch ran.
