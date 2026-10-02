# Invalid-access stops in the clean BusyBox census

The current committed-pass, round-16 census has 44 traced functions whose
first failure is `verifier_invalid_access`. The generic verifier-log audit
found `R* invalid mem access 'scalar'` in all 44 matching-image KVM logs. For
each, the same failing register appears as zero in a nearby verifier state.
One serial log has interleaved clocksource printk text, but still retains the
`R6=0` state and the later `R6 invalid mem access 'scalar'` error.

F's synthetic load entry deliberately passes null for pointer arguments
unless an argument has a context tag. Consequently, these load tests expose
zero-pointer dereferences early in the function body. This diagnoses a
**measurement limit** of the synthetic entry, not a verifier defect. It does
not prove all 44 zeros came directly from an entry argument, nor that a live
component with native-object handles would pass the verifier. No verifier
limit or bytecode was changed.

The per-function register/type/zero-state table is
`results/m2-busybox-current-passes-20261002/invalid-access.tsv`; full guest
logs are in that run's `census/guests/0/guest.log`. The outcome counts remain
73 BPF objects and 11 stock-verifier admissions among 977 selected names
(`current-passes.md`). Arena compat isolation is not verification.
