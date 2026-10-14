# BusyBox binding bulk, 2026-10-13

WK `184705Z` greedy_80: each selected binding and caller blocks **841 overlapping BusyBox paths**. P takes native imports, extern data and direct-binding availability across the **248 unavailable bindings**; SC keeps indirect-call target sets. P’s 37 root failures receive no individual fixes. [Complete key data and failure list](native-binding-bulk-20261013.csv).

| Group / generic step | Size | Newly admitted bodies | Check |
|---|---:|---:|---|
| Original PMU/APIC trampolines, callback prototypes from BTF | 27 | 0; 25 bindings registered | One bulk image/registration boot; 12 host metadata controls |
| Actual affected caller bodies, same source/image/compiler | 28 | 0 | 21 compile in each arm; 42 paired KVM loads |
| All declared entries | 241 | WK pending | 182 registered, 59 unavailable; names/reasons in CSV |

The C++ selector accepts explicit static-binding declarations and uses the unique original callback-member FUNC_PROTO and original text symbol; existing prototype/extent exclusions remain. Linux bodies, verifier semantics and budgets are unchanged. Two new declarations (`__SCT__x86_pmu_filter`, `__SCT__x86_pmu_schedule_events`) retain the variable-buffer-contract refusal. No entry differential, entry execution, new KOperation or separate whole-image batch.

Scoped imports increase 16→72. Four callers retain unresolved indirect sets (SC), three retain code-generation stack failures (U). Of 21 after-arm loads, five reject trusted-pointer nullability (V/U), one rejects existing `bpf_ebpfos_kop_bit64` registration (U), seven retain extern section placement and eight retain real ordinary callee/data dependencies. Six verifier arrivals are **not admissions**. The initial 14 setup failures dropped the retained inline-template path too early; corrected setup reruns only those cases, preserving both logs.

WK handoff: `.build/p-native-binding-bulk-20261013/image`, bzImage SHA256 `9c2866817e6498283d41c58f305766defba35c1aa5a6cd58a56bfbab94966c32`; kernel `d351b1e79da1bb834e628de3b263419dd8f0908f` pushed first. Caller compiler/driver/loader are frozen WK `221458Z`, lowering recipe WK `184705Z`, with identical extracted 28-root source in both arms. Compressed raw commands, metadata, all failures and objects: `results/p-native-binding-bulk-20261013/`. Both KVM guests are owned and bounded at 240 seconds; final power-off attempts halt, then the host reclaims them. The next P binding class is extern placement on these BusyBox closures; SC retains target-set closure.
