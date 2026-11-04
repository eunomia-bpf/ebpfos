# Retained scalar-formal ABI bulk

| Group | Size | Newly compiled | Newly admitted | Validation |
|---|---:|---:|---|---|
| Existing optimized-body C export | 3 entries /3 callers | 2 | WK pending | KVM5,628 registrations succeed; no per-entry differential |

WK's [last complete next-layer table](../../archive/history/wk-runs/wk-busybox-open-scope-20261014T200028Z-result/blocking-callees.csv) places `slab_alloc_node` on244 overlapping BusyBox paths. Same compiler (`c8c3aeb2c` source-formal transport), three selected canonical units and audited support: compilation0→2, no losses. `slab_free`20 and `slab_alloc_node`67 BPF instructions; `hrtimer_start_range_ns` clears its ABI stop, then reaches SC's tracepoint function-address stop. No admission or closure gain is claimed.

The existing exporter exposes actual retained inputs; erased scalar values are never invented. Six interfaces screened: three exports, three conservative refusals. Native originals,26,115 allocated machine payloads and all5,625 preceding BTF graphs remain unchanged. Every call still passes the matching-image prototype check.

A killed debug location has no LLVM value. Skip it; it cannot establish a live-formal map. Initial `va_alloc` generator crash and a failed control assertion are retained; corrected29 generic host controls pass (including the existing8,192 host comparisons). No new native-entry study/test or instruction family.

WK: use `.build/p-native-binding-bulk-20261014/live-inputs/image`, `native-live-inputs-20261014.def`, with the queued concrete-formal compiler. V retains caller/pointee typing; SC retains code-value/indirect closure.

Raw: `results/p-native-live-inputs-20261014/` (compressed). Adjacent [callers](native-live-inputs-20261014-callers.csv), [interfaces](native-live-inputs-20261014-interfaces.csv), [counts](native-live-inputs-20261014-counts.csv) and [registrations](native-live-inputs-20261014-registrations.csv) retain key data.

After push, retired 339 MiB of build intermediates; image inputs and complete machine object remain unchanged. Raw retained.
