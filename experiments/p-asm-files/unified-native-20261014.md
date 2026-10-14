# Unified BusyBox native bindings

| Group | Size | Newly compiled | Newly admitted | Differential / integration |
|---|---:|---:|---|---|
| Scalar-record exports plus formatted calls | 37 affected callers; 11 exports, 25 format bindings | 15; 13→28, losses0 | WK pending | Existing family differentials retained; four KVM load controls |

[Counts](unified-native-20261014.csv), [paired callers](unified-native-20261014-callers.csv).
The completed WK frontier gives `in_group_p` and `fdget_raw` 177 overlapping
BusyBox paths each; these are reach counts, not predicted admission gains.
P's formatted bindings and V's scalar-record exports now share one image.
All1,588 previous BTF graphs and11 export graphs agree; flags, aliases,
prototype-retention directives and69 argument contracts remain complete.

One owned four-vCPU/1GiB KVM guest registers1,588 IDs, return0; string controls
load0/−13 and typed-store controls0/−22. Guest reclaimed; no program or original
native entry executes. The same retained37 caller units and frozen9f631f46a
compiler with P's formatted-call pass run in both arms. No new compiler rule,
verifier/budget/KOperation change or whole-image batch. Existing family tests
are in the [P](formatted-bindings-20261014.md) and [V](../v-verifier/NATIVE-VALUE-CURRENT-20261014.md) reports; no per-entry tests were run.

WK next image: `.build/p-unified-native-20261014/image`, checker215e4ffe8;
SHA256 `f86692bb961339488040a4bcc0884f2d10899aeac98327bef7b74aabd6c41d71`. Definition: [unified-native-20261014.def](unified-native-20261014.def).
SC retains indirect/callback target closure; V retains caller type/provenance
and remaining pointer-format profiles. Active WK runs keep their selected image.
Compressed raw `results/p-unified-native-20261014/` retains merge/link commands,
BTF comparisons, both37-caller compiler arms and KVM triplets. Canonical assets
and archive members are borrowed in place; raw is retained until this report
and both CSVs are pushed.

CSV CRLF publication warnings were corrected; the failed check remains in raw.
