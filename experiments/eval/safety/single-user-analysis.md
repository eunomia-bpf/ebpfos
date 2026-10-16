# Verification and live rejection for the revised memory policy

Seven KVM guests complete with zero controller errors,368 fixed jobs and28
matching active/restored entry-byte snapshots. All800 static resource cases
and224 threaded cases complete and release their arenas. The revised C body
is accepted before publication, using the same type/layout and write-authority
inputs as the original. Verifier work is137 original /242 prior policy /
254 revised instructions, with the million-instruction limit unchanged.
Root JIT extents are380/457/457 bytes, not whole-call-graph sizes.
Raw: `results/ev-eval-20261016-12/`.
[Guest outcomes](single-user-completions.csv), [checks](single-user-checks.csv),
[real admissions](single-user-admissions.csv).

Two counted guests each refuse the same faulty real body three times while
the previous policy is active, then three times with the revision active:
12 attempts, not12 mutations. Every attempt returns EACCES with the actual
verifier's invalid scalar memory-access diagnosis. All four before-workloads
and12 after-workloads pass data/fork/COW checks; the latter windows record
4,848,024 real compiled calls. [Every refusal](single-user-refusals.csv).
Cold invalid-body refusals and stale-request checks also pass. These do not
test prepared-list fallback or arbitrary application-state preservation.

Both lifecycle repetitions still show33 retained VMAs and ENOMEM after code
rollback under a later lowered mapping limit. Known-region protection calls
recover17 VMAs and allocation under the same limit. The single-user condition
is a policy heuristic, not an ownership/lifetime proof or a general state
inverse. Read-only observation confirms its effect in the measured runs.
No verifier/JIT check, instruction budget, write authority or kernel image
changes. The matching Linux7.1.8/Clang18.1.3 image retains the inherited
2,048-subprogram cap and remains partial native Linux.
