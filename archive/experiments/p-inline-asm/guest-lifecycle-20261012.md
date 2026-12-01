# Guest ownership repair, 2026-10-12

Raw: `results/p-guest-lifecycle-20261012/` (retained as the same-name `.tar.gz`
after publication). [Key CSV](guest-lifecycle-20261012.csv),
[launcher inventory](guest-lifecycle-20261012.audit.csv).

The maintainer reported 23 orphaned guests, 28–62 minutes old, about 20 GB
held, and 16 single-process OOM kills in an hour. Those incident counts are
operator evidence, not independently reproduced here.

| Repair | Functions newly admitted | Control |
|---|---:|---|
| Independent timeout and parent-death kill on both timeout and QEMU | — | KVM timeout: 20.096 s, exit 124; controller SIGKILL: zero guest/timeout survivors |
| Guest shutdown followed by bounded host cleanup | — | Canonical Linux 7.1.8 #10 requests power-off but halts; host reclaims in 6.728 s |
| Shared launcher in 18 P launchers and WK | — | Seven host lifecycle checks; 64 scoped WK host checks; 18 P syntax checks pass |

Three successful KVM controls use the existing canonical image in place,
one CPU and 512 MB, sequentially. They test transport ownership, not kernel
instruction semantics or admission. The initial power-off control reached
the 60-second independent timeout because the image lacks power-off support.
The initial controller-death control removed both children, but its expected
exit status omitted GNU timeout's own SIGKILL exit; the corrected death-only
control passes. Both initial raw outputs remain.

**Maintainer:** confirmed same ownership gap in U `run-write-closures.py`,
V `closure_fixture_kvm.py`, `run-assembly-calls.py`,
`run-scalar-differential.py`, SC `run-closure.py`, `run-ops.py`, and the typed
memory/store test launchers. These still need the shared launcher.
The source inventory covers 256 QEMU-mentioning files, including tests and
delegating scripts; 237 lack visible ownership markers and need review,
rather than representing 237 independently tested failures.
WK source is fixed, preserving its unrelated recovery edits. Already running
controllers retain loaded code: WK must adopt this at its next completed
resume boundary. The final process inventory observed no PPID-1 QEMU and no
P lifecycle guest; another workstream's live WK guest was left alone.

The later [consumer repair/CSV](guest-consumers-20261012.md) fixes the named
U/V/SC paths and three typed-memory/store launchers (ten consumers total).
It retains fresh transport KVM evidence; the broad historical inventory above
is not an exhaustive current audit.
