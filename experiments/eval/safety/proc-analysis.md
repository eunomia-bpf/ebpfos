# Native allow/deny behavior at an ordinary filesystem entry

All 16 cases match separate native Linux through mount, credential changes,
lookup, open and read. Across eight successful guests,80 fixed jobs and
448 case loops pass 3,670,016 attempts. The primary six
supply 2,752,512 attempts: 1,548,288 allowed
reads with target/name/UID checks and
1,204,224 denied reads with exact EPERM
or ENOENT. This includes a group override permitting otherwise denied reads
under hidepid=1/2, while hidepid=4 still denies the cross-user non-dumpable case.
[Every outcome](proc-cases.csv), [guest completions](proc-completions.csv),
[all checks](proc-checks.csv).

The corrected counted pair observes all 16 cases in both compiled copies and
743,706 actual Boolean returns across counted phases, with no entry/return
deficit or recursion miss. Every return agrees with the scalar level and
controlled credential/mount state. The two earlier counter guests also pass
the workload but drop observations because their probe reads undefined upper
return-register bits; they supply no complete return comparison.
[Width correction and retained counts](../coverage/proc-analysis.md).

All eight entry-byte checks pass across the four compiled guests, including
the initial counter attempt. Each compiled guest rejects the constant-address
BPF probe with EACCES, refuses an invalid initial binding, refuses stale updates
with ESTALE and restores native code after deliberate termination of a sleeping
workload. Primary restoration is followed by
393,216 fresh permission attempts, including
both allows and denies. Each successful benchmark unmounts all 16 proc mounts,
removes its mountpoint and reaps both targets. [Healthy admissions](proc-admissions.csv).
The BPF probe is not faulty procfs C and the terminated workload is not an
executing replacement fault. The prior
[real faulty-memory-body refusals and continued library work](sodium-analysis.md)
remain separate evidence for that admission question.

This is a finite application/predicate differential, not a proof of Linux
security policy, every namespace/LSM configuration or complete kernel-state
equivalence. Restored code does not undo arbitrary effects. Source bodies,
field authority, verifier/JIT semantics and budgets are unchanged; old graphs
remain retained. The prior memory fragmentation/ENOMEM-after-code-rollback
counterexample and conditional usefulness limitations stay explicit. No
scheduler policy or new agent benefit is claimed.

Raw: `results/ev-eval-20261016-26/`. Eight successful real KVM guests: six primary arms and two retained initial counter attempts.
[Image, tools and scope](../overhead/proc-analysis.md).
