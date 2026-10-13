# Static candidate references

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Typed symbolic references for static-call candidates; preserve source states and target metadata | Pending WK | 430 compiler initializer references removed across 215 candidates; four caller bodies unchanged and LLVM-verified |
| Shared function identity for static and indirect references | Pending WK | Both compiler suites pass; old static registry control fails; NULL, empty sets and binding-to-binding references pass |

The scoped check covers AMD branch-add and x86 idle, each reached by
841 BusyBox / 1,579 CORE / 14,944 image roots (overlapping).
[Current priority ranking](TARGET-BARRIERS-COMPILATION-20261013.md) still leads
with delay. `default_idle` and `mwait_idle` lose two false initializer references
each. Source keys, selected state, every target and incomplete flags remain;
other source effects keep these bindings open.

[Key CSV](static-target-references-20261013.csv). Compressed raw:
`results/sc-static-target-references-20261013/evidence.tar.gz`.
Only four saved caller bodies were materialized; no whole-image pass, KVM
or canonical asset copy. Final WK `184705` admission is pending and predates
this rule. Last completed headline: **3,231 admitted / 2,987 closure-complete**.
