# Preserve process views when a resolver fails, 2026-10-16

RT's C resolver now returns transport errors instead of allowing a broken pipe
to kill the requesting process. It preserves the writing thread's signal mask,
previously pending SIGPIPE and installed handler. One optional monotonic deadline
covers request, partial offer and acknowledgement; transport failure makes the
connection unusable, so a late offer cannot satisfy a subsequent request. The
caller owns and closes the pipes, then uses a fresh connection. An acquired view
is closed if acknowledgement fails. Fully acknowledged verifier refusals remain
ordinary request outcomes. All work precedes selection and ordinary policy calls.

Separate four-vCPU/2 GiB native and compiled KVM guests pass in
`results/pp-recovery-20261016-03/`. Each has two UID/GID-1000 BusyBox groups,
without capabilities, exercising six faults apiece before normal version requests.
The raw-write controls reproduce the former transport's SIGPIPE termination in
two diagnostic children per guest; both corrected requester processes survive.
[Controls](../../archive/experiments/pp-process-versions/recovery-data/recovery-controls.csv),
[faults](../../archive/experiments/pp-process-versions/recovery-data/recovery-faults.csv).

| Fault, in each group | Result | Retained state |
|---|---|---|
| Request reader closed | EPIPE | Selected view, flags and all four VMAs |
| Four-byte offer followed by EOF | ECONNRESET | Same |
| Four-byte offer then stall; 50 ms deadline | ETIMEDOUT | Same; retry refuses and the late bytes remain available |
| Reader closes before acknowledgement | EPIPE | Same; copied descriptor closed |
| Broken pipe with SIGPIPE already pending | EPIPE | Same; pending signal and blocked mask preserved |
| Broken pipe with an installed handler | EPIPE | Same; handler unchanged and not invoked |

All 12 failed preparations per guest call no object callback, leak no local
descriptor, preserve generation/close-on-exec flags and refuse reuse of the
failed connection. Their 48 real `mprotect` requests and 49,152 additional
callback diagnostics retain denial. The four observed timeout intervals span
51.652–52.353 ms for a configured 50 ms; scheduling and poll
granularity preclude a hard wall-clock bound. The healthy resolver connection
then completes eight requests per guest: four applied updates, two stock-verifier
refusals and two callback refusals. This tests recovery through another connection,
not automatic restart of a failed resolver daemon.
[Requests](../../archive/experiments/pp-process-versions/recovery-data/resolve-requests.csv),
[outcomes](../../archive/experiments/pp-process-versions/recovery-data/resolve-outcomes.csv).

The groups hold different selected policies at all four rendezvous: versions 1/2,
then 2/1. All 32 subsequent real split requests, 16 shared-alias and 16 private-COW
checks pass. The unchanged private scheduler export stays the same graph; it is
retained rather than called through this view. Initial, replaced and unused
policy graphs retire at their expected barriers; all eight compiled policy/shared
graph IDs disappear after worker exit. Successful graphs still verify at 6/8/18
instructions, scheduler 14 and composer 21. No verifier, JIT, kernel or budget change.
[Programs](../../archive/experiments/pp-process-versions/recovery-data/resolve-programs.csv),
[lifetimes](../../archive/experiments/pp-process-versions/recovery-data/resolve-lifetimes.csv),
[refusals](../../archive/experiments/pp-process-versions/recovery-data/resolve-refusals.csv).

Callback-plus-loop cell medians span 2.148–3.066 ns compiled versus
3.037–3.340 ns native. None of the 32 compiled medians exceeds its native
counterparts; no general speedup follows. Each cell has 32 windows of 1,024 calls,
with 1,048,576 timed calls per guest; graph IDs keep loaded copies separate.
Maximum window averages are 145.013/52.335 ns compiled/native. These shared-host
window averages include the callback loop, exclude resolution/update work and
are neither syscall costs nor individual-call tails.
[Costs](../../archive/experiments/pp-process-versions/recovery-data/resolve-costs.csv), [samples](../../archive/experiments/pp-process-versions/recovery-data/resolve-samples.csv).

All 272 retained RT bindings (230 scheduler) restore, 2,062 entry-byte checks pass,
and all 36 complete compiled BusyBox blocks match native. The execution image,
272 objects/bitcode/field tables/sites and the 60-byte ordinary `__split_vma` caller
prefix remain identical: zero added version-selection instructions per call.
This reuses the prepared ready set, with no Linux rebuild or whole-image batch.
[Shared runtime](../../archive/experiments/pp-process-versions/recovery-data/shared-runtime.csv), [reuse](../../archive/experiments/pp-process-versions/recovery-data/reuse.csv),
[caller](../../archive/experiments/pp-process-versions/recovery-data/call-path.csv).

Two earlier pairs also pass at `results/pp-recovery-20261016-01/` and
`results/pp-recovery-20261016-02/`:
the first stalls before any offer, the second stalls after four bytes and enables
successful-request deadlines. The final pair normalizes remaining nanoseconds
before rounding to poll milliseconds across a second boundary.
[Attempts](../../archive/experiments/pp-process-versions/recovery-data/attempts.csv). Sources, build commands, binaries, raw
verifier output and the actually executed reporters remain in each raw run.
GCC 13.3, LLVM 18.1.3, QEMU 8.2.2 and retained Linux 7.1.8 #6 are unchanged.
`recovery_report.py` reproduces 16 small tables.

The native diagnostic VMA owner still attaches and rebinds operations. BusyBox
shells exec the C workers that issue the real split requests; this does not show
unmodified BusyBox automatically acquiring private kernel policies. General
task-entry routing, automatic attachment, larger components, layout migration,
arbitrary-object rollback and resolver supervision remain open.

After evidence commit `6ae5e6f1d` was pushed, all three owned build trees
were removed with no live process references: 866,955,264 allocated regular-file
bytes (826.8 MiB), counted by unique inode rather than net filesystem
reclamation. All 16 generated tables reproduce byte-for-byte after deletion.
[Build retirement](../../archive/experiments/pp-process-versions/recovery-data/build-retirement.csv) retains the path counts;
raw runs, borrowed inputs and foreign work remain.
