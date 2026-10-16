# Rejection and rollback with 224 and one-entry cohorts

Ten focused guests complete in `results/ev-eval-20261016-06/`, with zero
controller errors and **1,348 matching active-target/restored-byte checks**.
[Completions and actual image identities](union-completions.csv),
[checks](union-checks.csv). Three compiled arms install 224 entries each;
two isolate the already linked memory function. Each validates invalid-entry
refusal, stale-update refusal, native-prefix restoration after a terminated
workload, and successful recovery BusyBox work. A scalar-memory fixture rejects.

In both one-entry guests, an unsafe version of the actual memory replacement
also rejects `invalid mem access 'scalar'` before publication. The prior
binding remains native. This is the same injected version tested twice, not
two distinct bug classes. No faulty program is executed.

The resource experiment supplies a useful distinction: the verified merge
policy can still make a normal mprotect request fail earlier with ENOMEM.
That is a resource/functional regression, not a verifier bypass; memory-safety
admission alone does not guarantee a useful policy.
[Resource evidence](../usefulness/resource-analysis.md). The benchmark records
that error, verifies retained data and cleanup, and restores the guest's Linux
mapping limit. Zero controller errors does not mean those application requests
all succeeded.

The 352 fixed workload stdout checks match their separate native output.
That bounded check does not prove function/state equivalence. Rollback restores
bindings, not completed memory effects. Full-context contracts, suspended
frames, general migration and physical reclamation remain open. Kernel/image
limitations are the same as the other cohort reports; no verifier semantics,
budgets or product code change.
