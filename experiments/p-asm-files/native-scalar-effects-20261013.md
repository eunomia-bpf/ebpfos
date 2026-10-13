# Fixed scalar effects at native calls

Raw: `results/p-native-scalar-effects-20261013/` (compressed).
[Key data and affected callers](native-scalar-effects-20261013.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Derive complete fixed scalar parameter accesses from retained native bodies; check every caller storage domain | 0; WK pending. 550 false writer obligations removed in 57/60 scoped callers | 45 host controls pass; caller instructions unchanged by LLVM comparison; no new KVM or native-entry differential |

The shared caller check reduces unattributed sites from 1,921 to 1,371: 110 imported calls and 440 writes to their private scalar output slots. No new unattributed site appears. Remaining writes keep every previously open field open; this is a scoped effect repair, not whole-image closure or admission. SC/WK can consume the facts in their existing target-discovery pass.

The complete retained body must have only fixed primitive accesses through nonescaping parameters and fully decoded assembly without addressable memory. Global, dynamic, atomic, stack, opaque and function-address-as-integer effects refuse the summary. Caller checks preserve short buffers, callback slots and all overlapping native views. LLVM call attributes, instructions, kfunc prototypes, verifier budgets, native bodies and image `1cebc9028178` stay unchanged. No entry registration or KOperation was added.

The first comparison mixed an older caller preparation with the newer stock CPU-read importer; same-snapshot control/candidate preparation fixes that diagnostic. Failed imports, the initial host build and an incorrectly placed overlay declaration are retained separately. The corrected overlay declaration precedes the call. No guest ran in this step.
