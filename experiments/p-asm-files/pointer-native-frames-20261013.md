# Native caller scalar output slots

Raw: `results/p-native-pointer-frames-20261013/` (compressed).
[Key data](pointer-native-frames-20261013.csv), [callers](pointer-native-frames-20261013-callers.csv),
[pairs](pointer-native-frames-20261013-pairs.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Recover promoted scalar output slots for an unchanged, registered pointer ABI | WK pending; 110 imports across 57 of 60 scoped Linux callers; 22 frames unchanged | Completed 4,096 CPUID observations match separate native Linux, including four output words and guards |

Pointer matching alone restored zero frames because LLVM had promoted the
original scalar slots to registers. Recovery requires one exact assembly call,
direct fixed-width input loads, one output store per formal and complete tuple
coverage. Owned, initialized local slots have bounded lifetimes; the existing
kfunc prototype checks every call. Records, opaque pointers, additional effects
and nontrivial memory facts remain unsupported. The published compiler emits
the exact executed object. Host controls cover changed clobbers/types, incomplete
outputs, memory facts and 80 chained calls within the unchanged stack limit.

Both owned, bounded KVM guests exited. No new KOperation, registration or image;
original admission remains WK's result. This completes the current check.
Further native entries are registered only in bulk, without per-entry studies
or differentials; the next task ranks the 179 callers' uncompiled dependencies.
