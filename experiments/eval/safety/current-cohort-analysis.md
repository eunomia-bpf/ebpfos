# Current-cohort admission, refusal and restoration

All 281 entries load in each compiled guest, with two independent copies per
entry. All 256 fixed jobs succeed; each workload's complete output agrees
with separate native Linux. CPU hotplug, worker/pipe data and accounting
normalization/monotonicity checks pass. All 2,248 selected-target/native-prefix
observations match. [Guest outcomes](current-cohort-completions.csv),
[checks](current-cohort-checks.csv), [every healthy admission](current-cohort-admissions.csv).
These are bounded application/output checks, not per-function argument/result
or complete kernel-state equivalence.

Each of four compiled guests rejects a constant scalar-address BPF probe
with EACCES and invalid mem access 'scalar'. That two-instruction probe is
not a faulty Linux replacement. Four invalid binding requests preserve the
inactive descriptor; four stale requests return ESTALE and preserve version 2.
A deliberately signaled sleeping workload triggers existing recovery;
all 281 native entry prefixes are restored and BusyBox then passes.
Killing a workload is not faulting an executing kernel replacement.
The earlier [real faulty-memory-body refusals and post-refusal work](sodium-analysis.md)
remain the separate evidence for that stronger safety question.

The inherited 2,048-subprogram cap, unchanged verifier semantics and million
limit remain explicit. No source authority, instruction contract or budget
is relaxed. Restored code does not undo earlier effects: the prior memory
fragmentation/ENOMEM counterexample remains. General state recovery,
whole-frame drain and physical code/storage reclamation stay open. The
existing [ordinary memory-policy benefit](../usefulness/sodium-analysis.md)
is conditional on explicit unlock and is not remeasured on this 281-entry image.
No scheduler policy is changed.

Raw: `results/ev-eval-20261016-23/`, eight real KVM guests.
[Exact image, tools and method](../overhead/current-cohort-analysis.md).
