# Faulty admission preserves an active compiled memory function

Four independent compiled KVM guests submit the same faulty real
is_mergeable_anon_vma replacement while valid code is already active. Each
keeps the unchanged compiled version active for three refusals, then the
agent's revised memory policy for three more: **24 refused admissions**, not
24 distinct faulty versions. All return EACCES (-13), with the real verifier
reporting invalid scalar memory access. Raw:
`results/ev-eval-20261016-09/live-{counted,plain}/`.
[Every refusal](resident-refusals.csv), [checks](resident-checks.csv),
[guest outcomes](resident-completions.csv).

After every refusal, the manager reports the same active version and the
original Linux entry still jumps to the same valid compiled target. A fresh
userspace workload then completes 200,000 protection pairs plus fork/COW
checks through normal Linux calls. All eight before-workloads and 24 after-
workloads pass. In two counted guests, each after-work window records 404,002
entries into the active function: 4,848,024 calls in total, separately from
the ordinary timing guests. This establishes continued real calls, rather
than only an unchanged descriptor. Counts cover the whole guest window.

The evaluation controller retains its existing descriptor and issues no
publication request for rejected code. This tests active admission refusal;
it does not exercise RT's prepared-list replacement/fallback path, perform
post-publication effect undo or prove arbitrary state preservation. The
[earlier lifecycle counterexample](../usefulness/lifecycle-analysis.md) still
shows code rollback leaving resource state that needs application recovery.

Across this follow-up, ten guests complete with zero errors, 368 fixed
workloads pass and 1,056 entry-byte checks match. One descriptor-starved setup
returns 93 failed checks; its 32 exit126 workload rows and 508 passing byte
checks remain separately labeled and receive no successful-guest credit.
The old archived controller also succeeds after its inherited file limit is
raised. No verifier/JIT rule, verifier budget, source field authority or kernel
image changes. The inherited 2,048-subprogram cap remains explicit.
