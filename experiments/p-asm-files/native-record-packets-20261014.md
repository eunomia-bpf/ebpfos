# Compose scalar-record and packet ABIs

| Rule / group | Size | Newly compiled | Newly admitted | Differential |
|---|---:|---:|---|---|
| Ordinary C record export feeds existing scalar packet | 2 bindings /3 callers | 1 | WK pending | One generic C ABI family:8,192 KVM result/store/tail pairs match |

WK's [complete blocker table](../../archive/history/wk-runs/wk-busybox-open-scope-20261014T200028Z-result/blocking-callees.csv) places vmalloc on243 overlapping paths. Same frozen concrete-formal compiler, selected canonical units and admitted support:0→1 compilation/no losses. `__vmalloc_node_noprof` emits31 BPF instructions; kvmalloc reaches SC's tracepoint address stop. `mmap_action_complete` retains an earlier P ABI stop.

The intermediate native C export permits16 parameters; only the final five-slot wrapper registers. Scalar records remain pointer-free, complete and width-checked; pointers stay directly checked. No verifier, budget or KOperation change. KVM registers5,630 IDs; all5,628 old prototypes,2 native bodies and26,117 allocated machine payloads stay unchanged.44 host controls pass; the initial unsupported debug-expression control is retained. The differential executes generic C ABI wrappers, not BPF or Linux entries.

WK image: `.build/p-native-binding-bulk-20261014/record-packets/image`; `native-record-packets-20261014.def`. V keeps caller/pointee typing; SC keeps code-value/indirect closure. No separate full run.

Compressed raw: `results/p-native-record-packets-20261014/`. Adjacent [callers](native-record-packets-20261014-callers.csv), [interfaces](native-record-packets-20261014-interfaces.csv), [prototypes](native-record-packets-20261014-prototypes.csv), [counts](native-record-packets-20261014-counts.csv), [registrations](native-record-packets-20261014-registrations.csv).

After push, retired 340 MiB of build intermediates; image inputs and complete machine object remain unchanged. Raw retained.
