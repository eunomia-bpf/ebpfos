# PMU callers before source inlining

Raw: `results/p-native-pmu-callers-20261013/`; [key CSV](native-pmu-callers-20261013.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Preserve registered calls before optimization; import per original C module before merging | 0 measured; `x86_perf_event_update` newly compiles. Other 25 compiler outcomes unchanged | No native-entry differential; 16 host controls, 26 paired compiler checks, one real caller KVM load |

The unchanged original `arch/x86/events/core.c` uses the existing C++ passes and image `75764d09c4ff`. Its 26 affected originals gain 45 checked native sites (20 to 65); scoped compilation rises 12 to 13 with no loss. Saved WK `084455Z` places the new compiled body on 838 overlapping BusyBox paths; this is source reach, not an admission forecast.

The actual emitted caller stops before verification: libbpf open returns `-EOPNOTSUPP` for `x86_pmu` in `.data..read_mostly`, with zero verifier instructions/log bytes. No caller executes. The owned 240-second KVM guest powers off and is reclaimed; no kernel/registry change, new KOperation or whole-image batch.

WK handoff: `.build/p-native-pmu-callers-20261013/native.bc`, produced by [the reusable preparation tool](../../tools/componentizer/native_set/compile_original_unit.py). It imports before source-module names merge; its new body's LLVM graph equals the checked scope. Existing canonical IR remains unchanged. SC/U: the live `x86_pmu` data binding remains open; WK admission/closure pending. Initial inventory-layout failure is retained.
