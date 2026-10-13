# Native import source prototypes

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Recover a checked native declaration's exact logical prototype in source BTF | Pending WK; 0 established | Immutable ops-slot target set closes; old compiler fails; both compiler suites and five refusal controls pass |
| Retained source-unit comparison | 0 established | Seven scalar calls gain prototypes; three unresolved `get_current` calls unchanged; two bodies' instructions/operands/attributes unchanged |
| APIC native imports | 0 established | Nineteen calls checked in two bodies; candidate only, because WK retired the baseline input |

[Key CSV](native-prototypes-20261013.csv). Compressed raw:
`results/sc-native-prototype-20261013/evidence.tar.gz`.
Only four original bodies were materialized across the two inputs; no whole-image
pass, KVM or canonical asset copy. Native-image IDs are not reused in source BTF;
complete logical types and physical ABI must match. Abbreviated record graphs
remain unresolved. Existing native entries and opaque memory effects remain.
[Call priorities](TARGET-BARRIERS-COMPILATION-20261013.md) still lead with delay
(844 BusyBox / 1,586 CORE / 14,977 image roots, overlapping). WK `184705` lists
13,396 compiled delay blockers and 13,383 for devres release; shared unknown
writers keep the principal sets open. Its ten admission losses route to V,
with no BusyBox closure loss. This rule postdates that recipe; acceptance awaits
WK. Latest headline: **3,235 admitted / 2,994 closure-complete**.
