# A controller timeout did not own its KVM guest

The coordinator's October 12 report identified 23 PPID-1 guests using
`.build/p-l1-image-852c2c8c4`, holding about 20 GB for 28–62 minutes after
their controllers exited, alongside 16 single-process OOM kills in an hour.
The incident counts are inherited operator evidence. The
[repair report and CSV](../../experiments/p-inline-asm/guest-lifecycle-20261012.md)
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
argv and PPID when auditing guests; do not kill other lanes by matching
script text containing QEMU names.
