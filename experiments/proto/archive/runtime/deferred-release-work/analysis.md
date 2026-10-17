# Final release completed while its new work remained alive

This analysis covers both `results/px1-deferred-release-work-20261010a/`
(build diagnostic only) and `results/px1-deferred-release-work-20261010b/`
(real KVM execution). [measurements.csv](measurements.csv) has 64 case rows,
one build-failure row and one final module-count row: 66 records, 27,616 bytes.
Both raw directories are retained, compressed. The setup uses native Linux
code to isolate a runtime ownership question; it does not execute compiled
eBPF or replace/unmap module text.

## What ran

The unchanged small-probe runner built this directory's native C module
against `.build/kvm-test-kernel-x86_64` and built its C++ client with
`g++ -std=c++17 -O2 -static -pthread -Wall -Wextra -Werror`. It booted the
existing image directly with QEMU `-enable-kvm -cpu host -smp 4 -m 512` and
a small temporary initramfs. No image, canonical IR or BTF was copied, and
no whole-image batch was run.

The guest reported Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63,
SMP PREEMPT_DYNAMIC, built October 3, 2026. Host/module/client GCC and G++
reported Ubuntu `13.3.0-6ubuntu2~24.04.1`; linker 2.42; QEMU 8.2.2,
Debian `1:8.2.2+ds-0ubuntu1.18`. The raw console supplies the guest identity;
`compiler-qemu.txt.gz` supplies the host tools. These are native diagnostic
identities, with no stock-verifier admission claim.

Each case opens a control file owning a real `kref` reference and creates one
anonymous victim file holding another reference. In pending mode, a first
work item blocks a private ordered queue and owns one further reference.
The DROP ioctl calls ordinary `fput` on the victim's only file reference.
It records release and work-entry counters immediately after that call;
then returns normally to user space. The victim's release method takes a
work-owned reference, queues `retired_work`, and gives up the victim-owned
reference. The client observes state after DROP has returned. Running mode
also waits for work entry so its body is definitely sleeping at observation.

The JOIN ioctl either uses `flush_work` or `cancel_work_sync`. Except for
pending cancellation, a hard hrtimer releases the pending-mode blocker or
running-mode body after 3 or 20 ms. Pending cancellation does not arm this
timer and returns the cancelled instance's reference explicitly. Every JOIN
also joins the blocker and cancels/joins the timer before its final snapshot.
Thus reported drain duration covers this entire fixture cleanup, not only
the single work API. Close destroys the queue and frees the remaining object.
The client has one thread, so no producer races the joins in this experiment.

## Observations

All 64 DROP call-body observations saw release=0 and work entries=0. All
post-return observations saw release=1, queued=1 and one work-owned reference.
Release began after the recorded `fput` call-body endpoint in all cases.
Pending mode had entries=0, pending=1, busy=1 and three object references
(control, blocker, victim work). Running mode had entries=1, active=1,
pending=0, busy=2 and two references (control, victim work). Every body was
still incomplete. The file-release frame had returned before the post-DROP
observation because the dropping syscall had already returned to user space.

| Work state | API | Requested hold | Cases | Total kernel drain, min–max |
| --- | --- | ---: | ---: | ---: |
| Pending | Flush | 3 ms | 8 | 3.096460–3.156560 ms |
| Pending | Flush | 20 ms | 8 | 20.105400–20.174920 ms |
| Pending | Cancel | 3 ms, unused | 8 | 34.210–3,669.420 us |
| Pending | Cancel | 20 ms, unused | 8 | 33.120–85.070 us |
| Running | Flush | 3 ms | 8 | 3.097490–3.176100 ms |
| Running | Flush | 20 ms | 8 | 20.120010–20.208420 ms |
| Running | Cancel | 3 ms | 8 | 3.104630–3.141480 ms |
| Running | Cancel | 20 ms | 8 | 20.122490–20.173400 ms |

Pending cancellation returned true, skipped all 16 victim bodies and left
no work-owned reference. Its slowest complete drain also joined the released
blocker; these measurements cannot assign that outlier to cancellation,
scheduling or blocker joining individually. Running cancellation returned
false in all 16 cases but waited for the body to finish. Flush returned true
in all 32 cases and ran their bodies. The 48 executed bodies ended after the
timer wake and before JOIN ended. Body endpoint markers alone are not a
callback-return join; the work APIs establish that join here.

The `fput` call-body interval was 0.120–1.090 us. The release-method interval
was 0.360–27.640 us, and the whole DROP syscall interval was 2.340–43.860 us.
These are intervals for this instrumented fixture; the syscall interval
includes normal return processing and deferred release, while the call-body
interval excludes it. They are not ordinary component dispatch overhead.
The gap from release endpoint to JOIN entry was 1.780–158.130 us, with the
work reference still owned at the intervening observation.

Every final snapshot had refs=1, pending=busy=active=0, work_ref=blocker_ref=0,
and no running blocker. Every `work.func` still equalled `retired_work` after
flushing/cancellation. Draining therefore removed active work ownership but
did not erase the stored native callback address. That address was removed
with object storage at control close, not by pretending the join cleared it.
Module totals were: 64 objects created/freed, 64 victim files/releases/queues,
48 victim entries/completions, 32 blocker entries/completions, 64 work-reference
acquisitions/releases, 48 timer wakes and 64 joins; live objects=0. Client
reported 64 passes, module unload completed, guest `PX1_EXIT=0`; no WARNING,
Oops or kernel BUG was present. This is a bounded run, not a proof about every
kernel callback or every pointer holder.

## Source explanation, evidence handling and limits

`kernel/fs/file_table.c::__fput_deferred` queues user-task final release with
`task_work_add(..., TWA_RESUME)`. The source explains why the ordinary fput
call-body counters preceded release and why release finished before the
client's next observation. We did not trace task-work dispatch independently.
`kernel/kernel/workqueue.c` provides the native flush/cancel behavior used
here. The fixture prohibits further enqueue after this single release; it
does not test a producer that requeues, a second queue, component publication,
or retirement of real module text. Native file/module/control references keep
code and data resident. The lesson is an obligation for the compiled runtime's
effect ledger: include effects created by teardown, join running executions,
and deal with callback addresses in surviving storage separately.

Run `...20261010a` failed while compiling: `no_llseek` was undeclared. It never
reached QEMU. Removing the unused `.llseek` initializer was the only correction
before run `...20261010b`; file seeking is not exercised. The failed directory
has `build.log.gz` and tool versions only because the existing runner writes
its command manifest after launching QEMU. The CSV records the failed phase
without claiming execution. This is also a toolchain fact: this kernel lacks
that older file-operation symbol; leaving this unused operation unspecified
builds successfully.

The successful console switched to kvm-clock at 1.763424 s and contains one
watchdog notice at 3.861816 s that CPU 3's remote read timed out; no later
clock-source switch is reported. Timings include guest scheduling and this
run's clock behavior. That notice split case 24's `held_join_end_ns` field.
The module's final totals message split case 62's `held_release_begin_ns`.
The extractor removes those two exact observed inserted messages only in its
parsing view, preserving their original compressed raw stream and extracting
the module totals independently after `PX1_RESULT`. It checks the complete
matrix, state transitions, temporal ordering and actual final counts before
writing CSV. Initial extraction rejected mixed row/module keys before writing
CSV; parsing totals after their marker corrected the reporting parser only.
No fixture or executed behavior changed after the successful run.

Raw successful files are `build.log.gz`, `console.log.gz`, `commands.json.gz`,
`summary.txt.gz` and `compiler-qemu.txt.gz` (23,596 bytes total). Failed raw is
706 bytes. CSV regeneration was compared byte for byte before publication.
