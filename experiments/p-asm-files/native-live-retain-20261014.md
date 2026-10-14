# Unused native formals: retained-provider group

| Rule / group | Size | Newly usable | Newly admitted | Differential / check |
|---|---:|---:|---|---|
| Existing unused-formal projection | 11 | 3 | WK pending | 18 generic controls;12,288 host comparisons |
| Affected callers | 4 | 4 checked native calls | 0 measured | Compile4→4; no losses |

[Complete group/refusals](native-live-retain-20261014.csv),
[caller checks](native-live-retain-20261014-callers.csv),
[counts/identities](native-live-retain-20261014-summary.csv).
WK181433Z gives124 overlapping BusyBox paths. Three retained original bodies
have unused formals matching the optimized source ABI; eight barriers remain.
No constant formals guessed, per-entry tests, new KOperations or checker changes.

Owned4-CPU/1GiB KVM:5,577 IDs/register0/script0; no program or entry execution.
All5,574 previous full BTF graphs match. NativeSet checks the three projected
interfaces against the actual image; four real callers compile on both arms
with frozen43ee06c3a. No admission or closure gain is claimed.

WK image `.build/p-native-live-retain-20261014/image`, SHA`0d117f37078a562f5fbd2a57c850c9c223fada9c0e9c4c6130a4daf8c9770781`;
[definition](native-live-retain-20261014.def); capture list separate.
SC keeps code values/indirect sets; V/P retain the eight ABI barriers.
Compressed raw `results/p-native-live-retain-20261014/` retains export selection,
source/native shapes, image/BTF/KVM, generic controls and four caller pairs.
An initial live-pipeline import stops before any comparison and is corrected.
Canonical IR/BTF/images are borrowed. Raw stays until this analysis/CSVs push.
