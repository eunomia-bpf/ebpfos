# Analysis of an entered read under threaded descriptor replacement

Raw: [`results/px1-pipe-inflight-fd-rebind-20261010a/`](../../../../../results/px1-pipe-inflight-fd-rebind-20261010a).
The adjacent [measurements.csv](measurements.csv) contains all 24 cases,
48 columns and 3,975 bytes. Ten `run_*` columns repeat module-wide totals on
all rows; do not sum those columns across cases. This analysis and CSV are the
committed record for the run. `commands.json` records build/KVM invocations.
Successful silent Kbuild and static C++ build emitted an empty `build.log.gz`.
Host versions are in `compiler-qemu.txt.gz`, derived ranges in
`statistics.json.gz` and the runner's filtered summary in `summary.txt.gz`.
Raw remains compressed and untracked; none was deleted.

## Execution and setup

The existing small-probe runner built the native module and static C++ client,
loaded the module, ran the client and unloaded the module in real KVM with
four vCPUs, 512 MB and `-enable-kvm -cpu host`. It read the existing image in
place. Guest identity was Linux `7.1.8-00269-gb809cfaaf37b-dirty`,
#63 SMP PREEMPT_DYNAMIC, built Sat Oct 3 23:25:12 UTC 2026 with GCC 13.3.0
(`13.3.0-6ubuntu2~24.04.1`) and GNU ld 2.42. Host GCC/G++ were 13.3.0;
QEMU was 8.2.2 (`1:8.2.2+ds-0ubuntu1.18`). No eBPF compilation, stock
verifier admission or compiled runtime was executed. No product or kernel
source changed.

The module extends the prior native pipe-like device with reader-file lifetime
observations. Each object has anonymous reader/writer endpoint files, a bounded
64-byte queue and its own mutex/wait queue. Ring and linear layouts/algorithms
have distinct installed file operations. Task names select creation only.
The reader-file presence count starts at one and decrements in its final
release callback. It is a count of endpoint files whose release has not run,
not the kernel's file-reference count or descriptor count. Module-wide reader
release counts provide final cleanup observations.

For each original layout, six controls keep the fd unchanged and six cases
replace it. A reader and controller use `std::thread`, sharing one process fd
table; no fork or signal handler performs the replacement. Both old and opposite
objects exist before the reader starts. The reader uses the opposite creation
selector in both policies, so current task selection does not explain binding.
The controller follows this order:

1. Reader reports its TID and original fd binding, then calls read on that fd.
   Wait for one old-object entry, one registered waiter and reader state S in
   proc. Either leave the fd alone or call `dup2(new_reader, old_reader)`.
   Inspect both objects through their writer endpoints and inspect the fd's
   current binding through an ioctl.
2. Write 32 distinct bytes to the new object. Observe the report pipe for a
   nominal 30 ms without first-read completion. Then write different 32-byte
   data to the old object. Reader compares against old data and reports return
   timing plus the fd's current binding, then waits at a controller gate.
3. With the reader held before its second read, inspect old reader-file release,
   old/new entries and new queued bytes. Replacement leaves the old reader with
   no descriptor alias; control leaves it installed. For the control, enqueue
   a third distinct payload on the old object. Release the second-call gate.
   The next read must return the selected object's matching bytes.
4. Reader starts an EOF read on the same numeric fd. Observe its selected
   object's waiter and entry count. Close the unselected writer and observe
   another nominal 30 ms without EOF. Close the selected writer, receive EOF
   and join the reader thread. Controls additionally drain/compare the untouched
   new payload. Close both reader fds and proceed to the next case.

Report/gate pipes are ordinary Linux coordination, not the objects studied.
Queue/proc readiness is sampled, not a scheduler proof. The between-call gate
prevents a second lookup from obscuring first-call lifetime observations.
Original reader files are deliberately not retained by an extra alias in the
replacement cases. The old writer keeps their shared allocation alive until
its own close, so inspection through that writer remains valid after reader
release. After that writer closes, no old-object pointer is used again.

## Observed results

| Policy | Cases | Old reader file alive while first read held | Old reader file alive after first return | First data source | Second data source |
|---|---:|---:|---:|---|---|
| Unchanged fd | 12 | 1 each | 1 each | Original | Original |
| Threaded dup2 | 12 | 1 each | 0 each | Original | Replacement |

The target fd was 4 and source fd was 6 throughout. All 12 replacements returned
4 from dup2. The fd immediately reported the new object's view, but the old
object still had one entered read, one waiter and a live reader file; new
object entry count stayed zero. Writing the new object did not complete that
old call during 30.114–30.297 ms observations in replacement cases.

All 24 first reads returned the old object's exact 32 bytes. After first
return, old entry count was still one and new entry count zero; new payload
remained queued, 32 bytes. In replacements the old reader-file release had run,
with presence count zero; controls retained count one through the installed fd.
The reader's post-return ioctl reported the replacement view after dup2, even
though its completed read consumed old-object data. That ioctl is a fresh fd
lookup, not evidence of the first call's dispatch history.

The next read returned replacement bytes in all 12 replacements and the second
old payload in all 12 controls. Before EOF, original/new entry counts were
1/2 after replacement and 3/0 in controls. Closing the unselected writer did
not complete EOF during 30.117–30.598 ms replacement observations; selected
last-writer close returned zero in every case. Controls' untouched new bytes
were drained and compared afterward. Both objects' interruption counts stayed
zero throughout all 24 cases; no signal was sent and no explicit retry occurred.

The client compared 1,920 bytes: 24 first payloads, 24 second payloads and
12 control drains, each 32 bytes. There were no mismatches. All reader threads
joined. Module unload reported 48 created/freed objects, zero live objects,
zero wrong-layout accesses and 48 reader-file releases. It recorded 84 read
entries and 84 successful reads: three per replacement (first, second, EOF)
and four per control (plus drain). Writes totaled 60: two per replacement and
three per control. There were 48 completed sleeping reads (first and EOF per
case) and zero interrupted waits. The guest recorded
`PX1_CLIENT cases=24 status=pass` and `PX1_EXIT=0`; module unload succeeded
with no WARNING, Oops or kernel BUG.

## Timings and raw extraction

| Original layout / policy | dup2 interval, us | Old write to first-read return, us | Ready second-read interval, us | Selected last close to EOF, us |
|---|---|---|---|---|
| Ring / unchanged | Not called | 76.860–260.580 | 1.540–9.550 | 69.070–102.890 |
| Ring / replace | 0.750–1.530 | 84.360–150.370 | 1.790–2.170 | 72.390–195.940 |
| Linear / unchanged | Not called | 63.970–182.470 | 1.170–2.090 | 63.060–220.320 |
| Linear / replace | 1.190–1.610 | 146.480–703.520 | 1.610–2.140 | 114.130–639.940 |

The first call was deliberately held; its full elapsed time is not used as a
performance comparison. Wake/EOF intervals begin before controller write/close
and end just after reader read returns, excluding report reception. The second
interval measures a read with bytes already queued, from reader clock reads
around the syscall; gate waiting is excluded. It is a bounded native read
measurement, not ordinary component-call overhead. The dup2 interval includes
clock reads and syscall work. No switch latency or scheduling bound is claimed.

The full first-observation range across controls and replacements was
30.114–31.584 ms; EOF observations were 30.117–30.598 ms. Retained outliers
include control case 3's 31.584 ms observation, case 5's 9.550 us ready read,
and replacement cases 20/23's 703.520 us first wake and 639.940 us EOF.
No causal explanation is inferred from these values.

The guest selected kvm-clock. A three-line TSC instability diagnostic reported
inter-CPU skew, CPU2/CPU0 cycle readings and the watchdog message near case 1.
Out-of-tree module taint remains visible. The TSC diagnostic does not establish
kvm-clock failure or the cause of particular timing variation; retain it and
treat scheduling/clock overhead as limits.

That diagnostic split row 1 inside `new_entries_after_first`, as `new_ent`
and `ries_after_first`. The filtered runner summary omits its continuation and
cannot supply all key data. The [extractor](extract.py) reads the complete
compressed console and removes only that exact observed three-line diagnostic
shape from a parsing view, joining the recorded row fragments. It preserves
raw unchanged, supplies no expected cell in place of missing data, and requires
all 24 complete rows with exact fields/order plus observed module totals before
writing LF CSV.

CSV `rebind` is the controller policy. `dup_rc=-1` and `dup_ns=0` mark an
unperformed operation in controls. `old_held_*` is sampled after dup2/control
and before any payload. `first_fd_view_after` comes from an ioctl after first
return; it is the current fd association. `old_readers_after_first` records
final reader-file release while the next entry is held at its gate.
`drain_bytes=0` marks an unperformed drain in replacements. Method/lifetime
counters are bounded observations, not global old-code quiescence evidence.

## Mechanism and lesson

The inspected [read syscall](../../../../../kernel/fs/read_write.c) selects a file
at `ksys_read` entry and uses that file for `vfs_read` until the attempt returns.
The inspected [file lookup and dup2 code](../../../../../kernel/fs/file.c) takes a
file reference for lookup when the fd table is shared; dup2 replaces the table
slot and closes its previous descriptor reference. The entered call's reference
keeps the original file alive. A new syscall lookup selects the replacement.
Our reader-file release observations establish that lifetime distinction in
this setup, without inspecting private kernel reference counts.

Unlike [signal restart](../pipe-restart-fd-rebind/README.md), threaded replacement
here does not unwind the entered read or trigger a new first-call lookup.
Preserving source behavior requires retaining the file/layout/wait queue already
selected by that attempt while publishing the new fd binding for later entries.
Treating descriptor-table replacement as cancellation or quiescence would retire
code/state still needed by the blocked read. Equally, preserving the old binding
for later reads would ignore the source's update. A post-call fd query cannot
reconstruct which object an earlier call used.

This bounded device is not unmodified `fs/pipe.c`, the full POSIX pipe contract,
a concurrent fd-table stress test, actual live code replacement, layout migration
or automatic kernel views. Task names are a diagnostic creation selector. All
native module code stays mapped until all endpoint files close; final unload is
cleanup evidence, not an eBPF retirement proof. No ordinary-pipe differential
run was executed. Process exit, exec and cancellation were not tested here.

CSV size, syntax, links, compressed streams, recorded tool versions and temporary
build cleanup were checked. No canonical IR, BTF or image was copied and no
whole-image batch ran.
