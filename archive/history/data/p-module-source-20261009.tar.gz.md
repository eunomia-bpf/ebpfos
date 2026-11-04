# Assembly bodies from LLVM module source: historical evidence

Raw: `results/p-module-source-20261009.tar.gz`. Original key data: [p-module-source-20261009.tar.gz.key.csv](p-module-source-20261009.tar.gz.key.csv).
[Source/schema extract](p-module-source-20261009.tar.gz.schema.csv) preserves all four original tables,
actual saved writers/consumers, small saved JSON and the previous analysis's
technical observations. This review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Assembly bodies from LLVM module source | Unmeasured; no Linux-function/WK credit | Saved host batch controls; no KVM execution recorded here. |

## Current result and open problems

Saved whole-file diagnostics against source 2597a6e6 lift int3_selftest_callee and nop_func from LLVM module assembly. int3_selftest_asm remains unavailable at INT3. The earlier batch-control failure and later verified/final controls remain distinct. Unavailable bodies, exception semantics and full WK admission remain open; a host lift is not a Linux-body admission. Canonical input paths stay unchanged, with no canonical data copied.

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
