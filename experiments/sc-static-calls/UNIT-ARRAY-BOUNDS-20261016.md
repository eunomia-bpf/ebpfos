| Rule / group | Functions newly admitted | Differential test |
|---|---|---|
| Match implicit C/C++ array lower bound with explicit zero; complete six-caller saved mismatch group |0 proven;6 saved joins pass the type stop,1 completes LLVM linking,5 reach missing-call-debug metadata; prior controls lost0 |18/18 actual interfaces restored;14 array controls;4 unchanged LLVM bodies;4,096 paired host inputs,0 result differences;24 prior host comparisons |

Only source languages with zero-based arrays permit the missing zero. Unknown/non-C languages, nonzero/dynamic lower bounds, counts, dimensions, upper bounds, strides, qualifiers and complete pointee graphs retain their checks. No ABI, pointer authority, native layout or verifier rule changes.

This resolves the observed `bpf_iter_num_*` array-description mismatch in the six saved joins. The [native-edge repair](LATE-NATIVE-EDGES-20261016.md) still keeps those imports native in production; this replay adds no current WK admission or first-stop credit beyond that repair. The five later metadata failures remain visible. WK owns containing acceptance/closure; its active runs remain frozen.

[All functions/reach](UNIT-ARRAY-BOUNDS-20261016-functions.csv), [18 comparisons](UNIT-ARRAY-BOUNDS-20261016-comparisons.csv), [checks](UNIT-ARRAY-BOUNDS-20261016-checks.csv), [counts](UNIT-ARRAY-BOUNDS-20261016-counts.csv), [input identities](UNIT-ARRAY-BOUNDS-20261016-inputs.csv). Compressed receipts/exact derived inputs: `results/sc-unit-array-bounds-20261016/`; source-only build and scoped tools: `.build/sc-unit-array-bounds-20261016/`. LLVM/Clang18.1.3; no KVM, module/full batch or canonical copy. Initial invalid-debug controls and failed preparation are retained. Retire raw/build after analysis/CSV push.
