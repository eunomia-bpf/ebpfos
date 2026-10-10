# Numeric-only incoming pointer address words: historical evidence

Raw: `results/v-numeric-address-inputs-20261009.tar.gz`. Original key data: [v-numeric-address-inputs-20261009.tar.gz.001.csv](v-numeric-address-inputs-20261009.tar.gz.001.csv), [v-numeric-address-inputs-20261009.tar.gz.002.csv](v-numeric-address-inputs-20261009.tar.gz.002.csv), [v-numeric-address-inputs-20261009.tar.gz.003.csv](v-numeric-address-inputs-20261009.tar.gz.003.csv), [v-numeric-address-inputs-20261009.tar.gz.004.csv](v-numeric-address-inputs-20261009.tar.gz.004.csv), [v-numeric-address-inputs-20261009.tar.gz.005.csv](v-numeric-address-inputs-20261009.tar.gz.005.csv).
[Source/schema extract](v-numeric-address-inputs-20261009.tar.gz.schema.csv) preserves both copies of all four original tables,
actual saved writers/consumers, small saved JSON and the previous analysis's
technical observations. This review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Numeric-only incoming pointer address words | Unmeasured Linux gain; saved __lookup_mnt emits BPF | Saved hash/member control: 4,096 native/eBPF pairs, zero differences across six words; baseline nullable arithmetic rejected. |

## Current result and open problems

Compiler base `6db9c4d8` plus this rule retains WK `151459` stages and the existing `480d7d97` call-contract repair. Hashes, comparisons and container offsets use address words without granting a pointee. The saved profile changes are compiler descriptions, not admissions; core `__lookup_mnt` admission and execution remain unmeasured.

Separate four-vCPU guests use execution image #108 (`7ed99443…`), not canonical WK. Hash and container observers are independently accepted, with 307 processed instructions under the unchanged limit. Baseline rejects nullable container arithmetic. Reads, writes, escapes, stored pointers and reconstructed index bases remain excluded; extracted declarations retain their logical ABI and changed bodies are rechecked. The initial void-control comparison remains a separate saved attempt and is not summed with the final comparison. Host tests establish no KVM or concurrency result.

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
