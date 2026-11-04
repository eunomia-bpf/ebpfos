# Preserve native declarations through extraction

Raw: `results/p-native-declarations-20261013/` (compressed).
[179-caller CSV](native-declarations-20261013.csv), [comparisons](native-declarations-20261013-pairs.csv),
[key results](native-declarations-20261013-summary.csv).

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Preserve existing `.ksyms` declaration section, debug prototype and contracts in both extractors | WK pending; 215 declarations repaired across all 179 affected callers | 4,096 compiled / 1,024 separate native IRQ cases match; broken object refuses at open; two boundary controls pass |

The retained load diagnostics expose an object-opening failure in 179 native
callers. [WK's dependency-aware ranking](../../archive/history/wk-runs/wk-native-callers-20261013.md)
records their earlier missing compiled dependencies as the primary barrier.
This repair addresses the observed later failure and claims no closure gain.
Per-function extraction cleared declaration
sections and discarded their debug/contract metadata. The generic repair keeps
already declared ksym boundaries; cut ordinary eBPF definitions remain unresolved.
It creates no native import, prototype, KOperation or verifier exception.

One isolated control/candidate source snapshot extracts only the 179 affected
original callers from WK's prepared input. LLVM comparison finds zero instruction
changes; all 215 imported declarations retain their sections. The two extractor
controls also reject converting a cut definition into a native boundary.

One existing balanced-IRQ family exercises the actual extractors and the new
116-import image; no per-caller fixture is built. The identical broken object's
local BTF cannot resolve `native_save_fl`; no verifier admission or execution is
claimed for it. The loader deliberately counts only load-stage refusals as its
negative tests, so the final controller checks this earlier open-stage
counterexample separately without changing the object or loader. Two initial
negative-harness attempts, a host LLVM-declaration spelling error and a wrong
extractor option remain distinct retained failures. Four owned four-CPU/1-GiB
guests request power-off and are reclaimed. Full WK admission/closure is pending.
