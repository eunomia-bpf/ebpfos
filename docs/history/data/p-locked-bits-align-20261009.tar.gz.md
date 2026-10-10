# Source alignment for locked bit updates: historical evidence

Raw: `results/p-locked-bits-align-20261009.tar.gz`. Original key data: [p-locked-bits-align-20261009.tar.gz.key.csv](p-locked-bits-align-20261009.tar.gz.key.csv).
[Source/schema extract](p-locked-bits-align-20261009.tar.gz.schema.csv) preserves all four original tables,
actual saved writers/consumers, small saved JSON and the previous analysis's
technical observations. This review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Source alignment for locked bit updates | Unmeasured; no Linux-function/WK credit | Saved host constraint controls; no guest differential in this archive. |

## Current result and open problems

Against source f66fc8d2, baseline and candidate differ at the locked-bit memory alignment query. The saved owner delta records newly replaced BTR/BTS memory sites and their owners; it is a compiler inventory change. LLVM 18.1.3 compiler identities and the baseline refusal remain recorded. Stock Linux-body admission and execution are explicitly pending, so removed assembly sites supply no admission gain.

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

Raw removed after this analysis and its CSV were pushed (commit `e4d37e30`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
