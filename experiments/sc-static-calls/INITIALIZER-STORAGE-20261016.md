| Rule / complete group | Functions newly admitted | Differential test |
|---|---|---|
| Existing checked storage binding; 485 historical initializer failures | Unmeasured; 451 source contexts clear all declared-native stored-address obligations (2,652→139 obligations) | 485 LLVM-valid source contexts; not full compilation |
| LAPIC admission regression | Current type stage passes; admission recovery pending WK | Original body unchanged under llvm-diff; no runtime differential |
| Compiler-order regression test | 0; no new lowering or verifier rule | Nine host tests pass; deliberately wrong order fails |

[All functions and CORE/image reach](INITIALIZER-STORAGE-20261016-functions.csv), [counts](INITIALIZER-STORAGE-20261016-counts.csv), [groups](INITIALIZER-STORAGE-20261016-groups.csv), [remaining addresses](INITIALIZER-STORAGE-20261016-barriers.csv), [ranking](INITIALIZER-STORAGE-20261016-ranking.csv), [storage decisions](INITIALIZER-STORAGE-20261016-storage.csv), [checks](INITIALIZER-STORAGE-20261016-checks.csv), [inputs](INITIALIZER-STORAGE-20261016-inputs.csv).

Current WK wiring already binds original allocations before checking native initializer addresses. The new test protects that order. Of485 source contexts, 24 retain139 addresses and10 have no current declared-native candidate. This check skips assembly/refinement; retained addresses are not current WK first stops. Source reach overlaps and predicts no admissions. LAPIC imports one existing native declaration and passes type recovery on the current image; changed compiler/guest inputs prevent isolated attribution of its historical loss.

Full prototype, storage, ownership and lifetime checks remain. WK owns complete compilation/admission/closure. Raw `results/sc-initializer-storage-20261016/` retains compressed scoped inputs, withdrawn duplicate-binding header failure, incomplete direct-llc failure and corrected JSON-lifetime diagnostic. LLVM18.1.3; frozen source44eeb3696b67. No KVM or new native registration; canonical inputs borrowed. Retire raw and `.build/sc-initializer-storage-20261016/` only after this analysis/CSVs push.
