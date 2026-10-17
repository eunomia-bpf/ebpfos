# Successful exec releases mappings; early failures retain original methods

The real KVM run is
[`results/px1-scm-rights-cycle-mapping-exec-20261010a/`](../../../../../results/px1-scm-rights-cycle-mapping-exec-20261010a).
The adjacent [CSV](measurements.csv) contains 48 cases, 100 columns and
16,316 bytes with LF line endings. Nineteen repeated `run_*` columns describe
the single object, mapping and collector summaries; do not sum them. The
extractor checks the full console, case matrix, exec outcome, mapping holders,
fault views, payload verdicts, child exits and final release snapshots. No
result row or summary required parsing repair.

The runner built this native C module and static C++17 client, then booted
the existing image in QEMU 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.18`) with KVM,
four vCPUs and 512 MiB memory. The guest reports Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, `SMP PREEMPT_DYNAMIC`, built October 3
with GCC `Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Host GCC/G++ are
13.3.0 and ld is 2.42. This prototype changes no test-kernel source and runs
no eBPF, verifier admission or component replacement.

The native module reuses the preceding inherited-mapping fixture. Each case
creates a bounded ring object and linear object with distinct layouts and
reader/writer file operations. Each allocates one zeroed page. The ring page
contains magic at byte 0, view at byte 4 and 32 payload bytes at byte 8; the
linear page contains payload at byte 0, view at byte 32 and magic at byte 36.
Task comm selects creation only. Original reader mmap methods select distinct
ring/linear fault operations. Their fault methods validate the original
object, record the invoked view and supply its page with a page reference.
VMA open/close callbacks count holders; initial mmap explicitly records open.
This fixture studies file/mapping lifetime rather than the complete pipe ABI.

The parent maps one 4,096-byte page read-only with `MAP_SHARED`, using the
opposite task creation selector, and leaves it untouched. Each of two Unix
datagram receivers queues the other receiver and one reader through
`SCM_RIGHTS`. Both source reader descriptors close with `EBADF` checks, and
both senders close. Creating and closing an unrelated empty Unix socket pair
requests collection. With one external receiver retained, an observed
collector return followed by a 30.097–54.395 ms hold preserves both readers.
Only the selected object has a VMA and neither has faulted. This control
observes 48 collector returns. Request syscalls take 5.700–1,338.390 µs and
return-counter waits take 0.204–933.522 ms.

After closing the last receiver descriptor, the client creates two anonymous
control pipes and forks. It cannot inherit an external Unix socket root or
reader descriptor: all were closed before fork. The child closes both inherited
writers and the control device and reports ready, retaining the reader only
through its mapping. Its protocol pipe ends have no close-on-exec flag so the
new program can report after successful exec. Those ordinary pipe files do
not reference this reader or socket cycle. Parent control and writers retain
native module code and object allocations but no reader endpoint files.
This does not isolate the mapping's native code pin.

Fork returns in the parent after 0.111–9.848 ms; subsequent child-ready waits
take 0.143–139.403 ms and include scheduling and descriptor closes. Inspection
then finds one selected reader with two VMA holders and zero faults. Another
empty socket pair requests collection in 38.080–7,298.840 µs. Polling reads
collector counters before inspecting both readers, using nominal 100 µs
sleeps and a one-second timeout. All 48 cases observe the unmapped peer
reader absent 0.719–87.471 ms after request start, after 1–198 poll sleeps.
The selected reader retains both VMAs and zero faults.

Each collection interval observes one collector return. In 42 cases a newer
return counter is read before a subsequent inspection still finds the peer
reader present. The module's native return probe on `unix_gc` adds overhead
and records elapsed body times of 7.790–254.220 µs, including preemption.
Counter visibility does not prove departure of the return handler or native
frame. Request-to-release observations also include syscalls, scheduling,
file cleanup and polling. Final release may be deferred by `fput`; its worker
is not separately instrumented and no individual timing gap is assigned
solely to it.

Parent unmap takes 10.410–30.970 µs and leaves one selected reader, one child
VMA and zero faults. The parent then permits the child to prefault in half
the cases. Twenty-four children inspect magic, view and all initial bytes in
3.630–9.190 µs, recording one original fault. The other 24 remain untouched.
Before each exec attempt, inspection confirms one reader, one VMA and fault
count equal to the child prefault flag. Parent mapping pages are never touched.

The matrix is two ring/linear assignments, two selected readers, two child
page states, three exec outcomes and two last receivers: 48 distinct cases.
`outcome=0` executes `/client --after-exec ...`; `outcome=1` executes a checked
missing path; `outcome=2` executes an executable-permission file containing
unsupported text without a shebang. The client uses raw `execve`, without a
shell fallback. There are 16 cases per outcome, including eight untouched
and eight prefaulted child mappings. Creation selector is opposite the original
mapping view before every attempt and is explicitly restored in the new image.

| Exec outcome | Cases | Child timestamp to outcome report preparation | Parent trigger to received report | Reader / VMA after outcome | Child initial-layout check after outcome |
|---|---:|---|---|---|---|
| Success, untouched page | 8 | 0.604–5.669 ms | 0.803–9.643 ms | 0 / 0 | Not attempted |
| Success, prefaulted page | 8 | 0.547–3.754 ms | 0.687–4.940 ms | 0 / 0 | Not attempted |
| ENOENT, untouched page | 8 | 11.210–16.440 µs | 0.145–1.973 ms | 1 / 1 | 10.120–13.210 µs; one new original fault |
| ENOENT, prefaulted page | 8 | 12.290–18.850 µs | 0.147–2.864 ms | 1 / 1 | 0.700–1.150 µs; no new fault |
| ENOEXEC, untouched page | 8 | 46.450–189.550 µs | 0.180–6.077 ms | 1 / 1 | 7.510–11.720 µs; one new original fault |
| ENOEXEC, prefaulted page | 8 | 51.740–291.380 µs | 0.191–7.748 ms | 1 / 1 | 0.680–1.030 µs; no new fault |

The successful-exec child timestamp begins immediately before formatting the
timestamp argument and calling exec. Its elapsed span ends in the new program
after argument parsing and task selector restoration, before report write.
It includes executable loading and C++ startup and is not isolated syscall
cost or exact VMA teardown time. For failures the span ends after returned
`execve` and errno capture. Parent trigger-to-report spans additionally include
control-pipe communication and scheduling. `exec_returned=0, exec_errno=0`
is the new-program report convention; successful exec did not return zero
to the old program. Failures assert return -1 and record returned errno 2
(ENOENT) or 8 (ENOEXEC) with `exec_returned=1`.

All successful cases have zero readers and VMA holders by inspection after
the new program reports. The new image waits on its protocol pipe while the
parent holds for 30.104–34.962 ms and confirms the zero counts again. Its
process exit has not occurred: mapping/file cleanup belongs to successful
address-space replacement. The release snapshot records zero VMAs. These
cases never access the old address or explicitly unmap it; corresponding
touch, update, store and unmap timings are zero markers for unexecuted steps.
An old address can be reused by a new image, so no numeric-address accessibility
test is used as evidence of this object's ownership.

All 32 failures leave one selected reader and VMA after the report and a
30.107–35.845 ms hold. After that hold the child validates the retained page.
All 16 untouched failure cases fault through their original ring/linear
method, and all 16 warm controls stay at one fault. The parent's writer ioctl
then copies 32 new tagged bytes into the original page under its lock, taking
0.850–2.250 µs. A control pipe signal orders the child's update validation;
all 1,024 updated payload bytes and both unchanged layout fields match, taking
0.410–0.720 µs per check. There is no concurrent writer or migration test.

Explicit child unmap after failure takes 15.310–111.670 µs, allowing clean
reader-file release with zero VMA holders, active read bodies and waits.
All children exit zero after the final parent signal. Parent wait after the
completion report takes 8.230 µs–38.000 ms. Final inspection sees both readers
absent and all VMA holders gone; only selected failure objects record one
store. Selected successful objects retain only their diagnostic fault count
(zero or one), while all selected failure objects record one fault. Closing
parent writers frees every allocation. Counters decrement inside native
callbacks before C return, so they alone do not prove frame quiescence.

The local source explains the exec distinction.
[`begin_new_exec` and `exec_mmap` in `kernel/fs/exec.c`](../../../../../kernel/fs/exec.c)
install the new address space and put the old one.
[`mmput` / `__mmput` in `kernel/kernel/fork.c`](../../../../../kernel/kernel/fork.c)
call `exit_mmap` for its last user.
[`exit_mmap` / `tear_down_vmas` in `kernel/mm/mmap.c`](../../../../../kernel/mm/mmap.c)
unmap and remove the old VMAs, and
[`remove_vma` in `kernel/mm/vma.c`](../../../../../kernel/mm/vma.c) calls the close
hook before putting the retained file. This cleanup is independent of numeric
reader descriptors; none exists here. The missing path and unrecognized format
fail before address-space replacement. `begin_new_exec` marks a point after
which failures are fatal rather than ordinary returned errors; this prototype
does not test those later failures and does not generalize retention to them.

The module summary is `created=96 freed=96 live=0 wrong_layout=0 reads=0
writes=0 sleeping_reads=0 entries=0 interrupted_waits=0 reader_releases=96
dirty_releases=0 mappings_opened=96 mappings_closed=96 map_faults=40
map_stores=32`. Opens/closes are 48 parent and 48 inherited child VMAs.
Faults are 24 child prefaults plus 16 later faults in untouched failures.
Ordinary read-body counters do not count faults. Collector totals are
`started=96 finished=96 total_ns=910740 missed=0`, accounted for by 48 rooted
and 48 collection-interval returns. Client and shell report success; unload
completes. This bounded control covers neither shared address spaces between
tasks, multithreaded exec, VMA splitting, memory pressure nor code replacement.

The CSV retains case 45's 933.522 ms rooted return wait, case 36's 139.403 ms
child-ready wait, case 15's 87.471 ms peer-release observation and case 39's
38.000 ms reap wait. The elapsed observations include scheduling and syscall
overhead; no individual cause, layout speed ranking or guaranteed bound is
claimed. The guest selects `kvm-clock` and reports normal module taint, with
no client failure, `WARNING`, `Oops`, kernel BUG or watchdog read timeout.
Raw contains compressed full console, successful empty build output, filtered
summary, compiler/QEMU versions, derived ranges and `commands.json`. Raw is
retained untracked; temporary builds were removed. Existing image read in
place, with no whole-image batch.
