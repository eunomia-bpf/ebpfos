# Native read effects

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Complete retained native bodies prove absence of addressable writes; preserve reads | Pending WK | 13 false writer effects removed in ten unchanged source bodies; LLVM verification passes |
| Preserve precise scalar summaries before opaque read facts | Pending WK | Data-only read stays data-only; callback storage retains reads; LLVM attributes unchanged |

The shared callback control closes 11 target sets after four false writers
disappear; opaque reads prevent callback encoding. Native effect/refusal and indirect-call
controls pass. These are host compiler checks, with no KVM differential.

[CSV extract](native-read-effects-20261013.csv). Raw:
`results/sc-native-write-effects-20261013/evidence.tar.gz`. Canonical assets
were read in place. The affected callers reach 841 BusyBox, 1,579 CORE and
14,948 image roots (overlapping), using WK's saved graph and shared reachability
tool. [Leading target barriers](TARGET-BARRIERS-COMPILATION-20261013.md)
remain delay, clock, xattr and wait; other unknown writes keep their sets open.

The last completed WK headline remains **3,231 admitted / 2,987 closure-complete**;
BusyBox **60/1,012**. WK `184705` admission results are pending. Initial
volatile-load refusal is retained and added to the existing lesson. Native
entry choices and registrations stay as recorded in `docs/native-set.md`.
