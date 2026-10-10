# Read-only addresses from exact source-global record cells: historical evidence

Raw: `results/v-global-record-addresses-20261009.tar.gz`. Original key data: [v-global-record-addresses-20261009.tar.gz.001.csv](v-global-record-addresses-20261009.tar.gz.001.csv), [v-global-record-addresses-20261009.tar.gz.002.csv](v-global-record-addresses-20261009.tar.gz.002.csv), [v-global-record-addresses-20261009.tar.gz.003.csv](v-global-record-addresses-20261009.tar.gz.003.csv), [v-global-record-addresses-20261009.tar.gz.004.csv](v-global-record-addresses-20261009.tar.gz.004.csv), [v-global-record-addresses-20261009.tar.gz.005.csv](v-global-record-addresses-20261009.tar.gz.005.csv).
[Source/schema extract](v-global-record-addresses-20261009.tar.gz.schema.csv) preserves both copies of all four original tables,
actual saved writers/consumers, small saved JSON and the previous analysis's
technical observations. This review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Read-only addresses from exact source-global record cells | No measured Linux gain; core lowering only | Final saved control: 4,096 native/eBPF pairs, zero differences; initial failed attempts remain separate |

## Current result and open problems

The saved LLVM 18.1.3 rule preserves source-cell loads and ordering. Host cell/extraction checks exclude owned fields, writers, atomic, union, opaque and unknown declarations. In `__absent_pages_in_range`, read-helper lowering improves from none to four, but stock admission was not measured. Historical WK `151459` still rejected that callee; these rows establish no new admission. The saved whole-read comparison likewise marks admission unmeasured. Types were built from `4e3a2f29` plus this rule, with previously committed subprogram/packet stages. Only the final `v_global_record_lookup` comparison completed on separate runtime image #108 (`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`). Earlier target-triple and verifier-name failures are retained. WK recovery, whole-kernel boot and BusyBox execution remain pending.

Source/compiler identities, commands and failed attempts remain in CSV.
Host replay, source inventories and artifact/ELF classifications are build
diagnostics, with no boot/BusyBox or concurrency proof. Original large lists
retain their selected counts/distributions; repeated log lines retain
occurrence/first-last information rather than full repetition order.

## Table meaning

The ownership declarations and decimal expected IDs match historical
`e3a8a9736` and `1f8543dc9`: owned pointer/count declarations and `zero owner
field` are distinct directives; IDs belong to the historical fixture image.
The other two tables already have explicit distinct named headers. Their
saved C++ writer and image-ID consumer confirm recipe/opcode/encoding,
operation, descriptor, service and ABI fields. Recipe proof/hash labels
record historical catalog data; they establish no new proof, admission or
current-image identity. Exact fixture-table comparison also matches
`1f8543dc9`. The removed migration route is not restored.

## Retention

All four unnamed table-schema holds are resolved; the two explicit-header tables also retain source evidence. Raw remains until this analysis
and every companion CSV are pushed. Earlier positional observations remain
alongside the named recovery.
