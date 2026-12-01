# A controller timeout did not own its KVM guest

The WK [trusted-source integration CSV](../../experiments/wk-whole-kernel/w2/runs.csv)
also records a teardown-observer race: reading `/proc/PID/stat` while the
process exits can raise `ESRCH` during the read, as well as `ENOENT` while
opening it. Both mean that the observed process is gone. The lifecycle test
handles both exceptions; the actual timeout and parent-death behavior is
unchanged.

The maintainer's October 12 report identified 23 PPID-1 guests using
`.build/p-l1-image-852c2c8c4`, holding about 20 GB for 28–62 minutes after
their controllers exited, alongside 16 single-process OOM kills in an hour.
The incident counts are inherited operator evidence. The
[repair report and CSV](../archive/experiments/p-inline-asm/guest-lifecycle-20261012.md)
retain the scoped KVM checks and source audit under
`results/p-guest-lifecycle-20261012/` and its compressed archive.

Controller polling deadlines and `finally: terminate()` do not run after
SIGKILL or an OOM kill. Guest init scripts that idle after their completion
marker amplify this failure. A timeout subprocess alone is insufficient:
it can die with its controller while leaving QEMU alive.

The shared [launcher](../../tools/kvm_guest.py) sets Linux
`PR_SET_PDEATHSIG(SIGKILL)` separately in the timeout supervisor and QEMU,
checks the startup parent-death race, and supplies an independent GNU timeout
with a five-second kill escalation. Python controllers get a private process
group for ordinary cleanup; shell launchers use the same owned exec chain.
An exec helper avoids Python `preexec_fn` in WK's threaded controller.

Guest init requests shutdown after flushing output. Canonical Linux 7.1.8
#10 reported `Power off not available: System halted instead`; that is not
QEMU exit. The host grants a short shutdown grace, then reclaims the group.
The initial control was reclaimed by its independent timeout at 60 seconds;
the corrected shutdown control finished in 6.728 seconds. A separate
20-second KVM timeout and a controller SIGKILL control passed, the latter
with zero guest/timeout survivors. Seven host checks include SIGTERM refusal,
startup parent loss and shell launch ownership. No verifier semantics change.

The same source gap was found in WK, U, V, SC and typed-memory harnesses;
the report names remaining consumers. WK source and eighteen P launchers
adopt the helper. Existing running controllers need to reload the changed
orchestration at a completed boundary. Inspect actual `/proc/<pid>/cmdline`
argv and PPID when auditing guests; do not kill other workstreams by matching
script text containing QEMU names.

The [remaining-consumer repair/CSV](../archive/experiments/p-inline-asm/guest-consumers-20261012.md)
applies that same launcher to ten named U/V/SC and typed-memory/store paths.
Their controller deadlines and `finally` blocks had remained unchanged after
the shared helper landed; adoption is required at each actual QEMU launch.
The old post-completion sleep loops now request power-off after a serial flush
delay. Ten import/source checks and seven host controls pass; three fresh KVM
transport controls retain a 20.061-second timeout, zero survivors after
controller SIGKILL and host reclamation of the halted power-off guest in
7.159 seconds. The compiler workloads were not rerun. Compressed evidence is
`results/p-guest-consumers-20261012/`; broader unreviewed legacy launchers remain
separate from the ten repaired paths.

The [RT allocator migration/input run](../archive/experiments/rt-component-runtime/pcpu-arrivals-analysis.md)
adopts the same helper at the shared per-CPU prototype transport's actual launch.
Fresh paired source comparisons retain wrapped argv and host reclamation after
power-off; this is adoption evidence, not a new controller-SIGKILL test. Its
acknowledged FIFO also requires terminating the producer when the controller
fails: waiting for that producer otherwise waits for an acknowledgement the
exited controller cannot send. A deliberate invalid-mode KVM control returns 2,
terminates the producer and successfully collects the error output. Normal
source/layout comparisons and the default regression complete separately.

That repair also exposes a normal-exit race: polling only while QEMU is alive
can miss the marker it wrote immediately before exiting. The
[collection-tail host control](../../runtime/tests/test_guest_consumers.py) reproduces
three false failures and one false completion status in the actual consumer
logic. Read the final serial after cleanup, retain the original successful
status/CPU/output checks, and distinguish observed completion from actual host
reclamation. All four corrected tails pass. The initial extraction omitted
the pre-launch local flags; both that diagnostic error and the corrected
before/after results are retained in the same raw directory.

The [legacy-consumer review/CSV](../archive/experiments/p-inline-asm/guest-legacy-20261012.md)
extends adoption to six M2/U/test Python controllers and ten shell consumers.
A shell `timeout` still lacks controller-death ownership; the new shell-SIGKILL
host control observes both descendants exit through the shared exec chain.
Eight host lifecycle and four collection controls pass; compiler workloads were
not rerun. The 289-file source scan also names 91 remaining prototype raw-launch
sites and excludes WK's command-reference mock. A source reference to the
helper is not dynamic ownership evidence, and this review claims no new orphan
incident or KVM admission. Raw is `results/p-guest-legacy-20261012/`.

The [CR4 read differential/CSVs](../../experiments/p-asm-files/native-cr4-differential-20261012.md)
found a remaining completion sleep loop in the shared native-family transport,
which already used the owned launcher. It now requests guest power-off and
calls shutdown in `finally`, also retaining the final serial and reclamation
verdict. Both separate guests complete and are reclaimed in 9.572/10.039
seconds; this image reports power-off unavailable and halts, so host cleanup
still matters. The independent 240-second wall-clock timeout and parent-death
ownership remain unchanged. This is normal-completion execution evidence,
not another controller-SIGKILL test or a newly observed orphan incident.

The [prototype cohort repair/CSVs](../archive/experiments/p-inline-asm/guest-prototypes-20261012.md)
closes the 91 previously named prototype findings: 90 adopt the owned launcher
and one was already repaired. Twelve also lacked exception cleanup, and twenty
idled after completion; all now call shutdown and request power-off. A retired
native-address transport had an independent timeout but lacked parent-death
ownership and is repaired too. Eight host lifecycle and six actual collection
controls pass; no new KVM workload or orphan incident is claimed. The broader
Python scan distinguishes WK's compiler reader and initramfs `cpio` from guest
launches. Its initial piped `rg` invocation omitted a search path and read stdin;
an explicit `.` is needed for this source scan. Controller-block tests select
the innermost launch block, preserving outer function returns; the initial
outer-block extraction error and corrected controls remain compressed.

The W4 scope test run exposed a startup race in the TERM-refusal fixture: its
half-second deadline could expire before the inner Python installed SIG_IGN,
so the correct launcher returned 124 instead of reaching forced kill. Block
TERM only across launch, restore the controller mask, and let the child
unblock it after installing its handler. Require its ready output as well
as SIGKILL, so an unstarted child cannot satisfy the test. The launcher and
its production timeout stay unchanged. Raw failure is retained in
`results/wk-w2-current-build/make-test-w4-scope-detached.log`.
