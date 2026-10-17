# Analysis of sleeping readers across a creation-view change

Raw: [`results/px1-sleeping-pipe-views-20261010a/`](../../../../../results/px1-sleeping-pipe-views-20261010a).
The adjacent [measurements.csv](measurements.csv) contains all 12 cases,
28 columns and 1,448 bytes. Seven `run_*` columns repeat module-wide totals
on each case row; they must not be summed across rows. This analysis and CSV
are the committed record for the run. `commands.json` records build and KVM
invocations. Successful silent Kbuild and the C++ build emitted an empty
`build.log.gz`; host versions are in `compiler-qemu.txt.gz`, derived timing
ranges in `statistics.json.gz`, and the runner summary in `summary.txt.gz`.
Raw remains compressed and untracked; none was deleted.

## Execution and setup

The existing small-probe runner built this native kernel module and static
C++ client, loaded the module, ran the client, then unloaded it in real KVM.
The guest used four vCPUs, 512 MB and `-enable-kvm -cpu host`. The existing
image was read directly. Guest identity was Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC, built
Sat Oct 3 23:25:12 UTC 2026 with GCC 13.3.0
(`13.3.0-6ubuntu2~24.04.1`) and GNU ld 2.42. Host GCC/G++ were 13.3.0;
QEMU was 8.2.2 (`1:8.2.2+ds-0ubuntu1.18`). No eBPF program was compiled,
admitted or executed. No product runtime or kernel source was changed.

The module exposes a creation ioctl returning anonymous reader/writer endpoint
files for one bounded 64-byte queue. View 1 stores common state before ring
metadata/data; view 2 stores linear data/metadata before common state. Their
file operations call the appropriate ring or linear read/write algorithm.
The common object holds its mutex, wait queue, endpoint reference count and
writer-file count. A reader waits interruptibly for bytes or no remaining
writers. A writer publishes bytes under the object mutex and wakes that
object's wait queue. The final writer-file release decrements the writer count
and wakes readers; the final endpoint release frees the shared allocation.

A task name `px1-a` selects view 1 at creation; the other test name selects
view 2. This is a native diagnostic surrogate for a creation view, not a kernel
view implementation. Installed endpoint file operations and private object
pointers select all later operations; task names do not select those calls.
The module owner on anonymous file operations keeps module code mapped through
endpoint lifetime. Allocation/publication error paths release files and reserved
fd numbers, although allocation/copy failures were not injected in this run.

Six cases for each creator view do the following:

1. Create old reader/writer endpoints and duplicate the writer descriptor.
   Fork a child, which closes both inherited writer aliases, adopts the opposite
   task name and reads the inherited old reader. Parent closes its reader alias.
2. Wait until the old object's ioctl reports one waiter and an active wait queue,
   and `/proc/<child>/stat` reports state S. Only then change the parent's task
   name and create an object in the opposite view. Verify a 32-byte roundtrip
   through that new object's operations, close it, and recheck the old binding.
3. Write a distinct 32-byte payload to the old object. Child compares every byte,
   sends its read result/time/binding through a separate ordinary Linux report
   pipe, then issues a second read for EOF. Parent again observes the object's
   registered waiter and child state S.
4. Close the parent's original writer descriptor while its duplicate remains.
   Check that writer-file count is still one, the waiter remains registered and
   queued bytes are zero. Observe the report pipe for a nominal 30 ms with no
   EOF report. Close the remaining alias, receive EOF, and join the child.

The waiter and task-state observations are samples, not a proof against every
possible wake or scheduler transition. Their ordering establishes that the
old read has registered and slept before changing the creation selector.
Report pipes carry fixed-size records well below `PIPE_BUF`; they are test
coordination, not the objects whose two implementations are studied.

## Observed results

| Original view | Cases | Child/current new view | Retained old object view | New object view | Payload mismatches | Premature EOF |
|---|---:|---:|---:|---:|---:|---:|
| Ring, 1 | 6 | 2 | 1 | 2 | 0 | 0 |
| Linear, 2 | 6 | 1 | 2 | 1 | 0 | 0 |

Every first and EOF wait had one reported waiter. The initial and
post-one-alias-close writer-file counts were one in all cases. Initial and
post-alias-close queued-byte counts were zero (checked by the client).
The old reader reported its original binding before the first read and after
EOF, even though the child used the opposite creation selector throughout.
The parent's fresh objects selected the opposite layout/operations and
completed matching roundtrips.

All 12 old-object data reads returned 32 matching bytes, and all 12 subsequent
EOF reads returned zero. All 12 new-object transfers also matched 32 bytes,
for 768 bytes compared across the 24 transfers. All children exited zero.
Module unload reported 24 created and 24 freed objects, zero live objects,
zero wrong-layout accesses, 36 completed reads, 24 writes and 24 completed reads
that had entered the wait path. The 36 reads include 12 old data reads,
12 old EOF reads and 12 new data reads. It recorded
`PX1_CLIENT cases=12 status=pass` and `PX1_EXIT=0`; module removal succeeded.
There was no WARNING, Oops or kernel BUG.

## Timings and raw extraction

| Original view | Write start to child data-read return, us | Last close start to child EOF return, us | No-EOF observation, ms |
|---|---|---|---|
| Ring | 37.570–267.960 | 67.390–252.310 | 30.118–30.384 |
| Linear | 42.820–160.170 | 82.750–138.540 | 30.123–34.190 |

The first sleeping-reader observation took 0.767–3.318 ms for ring and
1.150–14.350 ms for linear. Observing the second wait took 11.280–355.530 us
for ring and 11.160–72.390 us for linear. These intervals include ioctl/proc
sampling, a 1 ms retry sleep when needed and scheduling. Linear cases 6, 9
and 11 took 14.350, 11.723 and 12.395 ms respectively for the first observation;
case 6's no-EOF interval was 34.190 ms. Those outliers remain in the CSV.
No causal explanation is inferred.

Payload/EOF latency starts before the parent's write/close syscall and ends
after the child's read syscall returns. It includes syscall work, wakeup,
scheduling and clock reads; receiving the report happens afterward and is
excluded. The quiet observation tests a bounded interval with one alias held;
it does not prove arbitrary scheduling or lifetime bounds. There is no switch
pause, ordinary-call overhead comparison or general performance claim.

The guest selected kvm-clock and printed a watchdog remote-CPU 1 read timeout
before the cases. Out-of-tree module taint remains visible. Those facts limit
timing interpretation and remain in the raw console.

The module-unload summary printk interleaved with user console row 11, splitting
`initial_waiters` as `ini` followed by the summary and then `tial_waiters`.
The runner's filtered summary alone therefore omits that row's trailing fields.
The [extractor](extract.py) reads the complete compressed console, parses and
validates the one module-summary event, and removes only that captured event
from its parsing view to join the two adjacent row fragments. Raw is unchanged;
no cell is filled from an expected value. It then requires exact fields/order,
all 12 rows, correct bindings, counters and exit markers, and copies observed
module totals into the `run_*` columns. Expected totals are checked, not used
to replace missing observations. CSV uses LF newlines.

## What it teaches and limits

Object-bound layout, locks and wait queues remain relevant while a task sleeps.
Changing which implementation creates future objects must preserve the object
and callback frame already entered by another task. In this setup, selecting
operations from the reader's current task name would use the wrong algorithm
for the inherited object's layout. This prototype keeps each object's original
file operations, allocation and wait queue until its actual endpoint lifetime
ends. It demonstrates coexistence of two native object implementations across
a creation-selector change, not replacement of code already executing.

EOF depends on writer file descriptions and their last references, not a
count of `close` syscalls or the creator changing view. Fork/dup aliases share
an endpoint file. Closing the child's inherited aliases and the parent's first
alias does not invoke final writer release while the last alias remains. Final
release wakes the original object's reader. Linux file references also keep
that object alive for entered operations; module-owner references keep its
native operations mapped. The inspected
[anonymous inode file creation](../../../../../kernel/fs/anon_inodes.c) acquires the
file operations' module owner reference. The prototype installs endpoint files
with `anon_inode_getfile` rather than manually changing inherited file operations.

This bounded device does not implement unmodified `fs/pipe.c`, blocking writes,
`poll` on the test endpoints, pipe-open handshakes, `SIGPIPE`, full POSIX pipe
semantics, restart after signals, BTF migration, automatic view/ownership
analysis or actual old-code reclamation. No separate ordinary-pipe differential
run was executed. All native code stays mapped until every endpoint closes;
successful final module unload is a cleanup observation, not an eBPF retirement
proof.

CSV size, document links, compressed streams and temporary build cleanup were
checked. No canonical IR, BTF or kernel image was copied and no whole-image
batch ran.
