# Accounting source readback; timing cancelled

Question prepared before the maintainer changed direction: would two constant
counter addresses avoid dynamic address work in idle-time accounting?

Setup/result: source IR extraction only. No compiler transformation, verifier
load or KVM execution started. The operator stopped new timing studies.
Existing `account_idle_ticks` already contains the source idle update inline;
there is no wrapper call to remove. Both idle bodies select counter index5/6
then perform one read/add/write. The volatile I/O-wait read remains essential.

What it teaches: inspect the whole emitted body before proposing inlining.
This preparation supplies no performance or admission claim. Continue with
instruction-by-instruction caller/body comparison instead of this timing plan.
[Analysis](analysis.md), [source shapes](source-shapes.csv).
