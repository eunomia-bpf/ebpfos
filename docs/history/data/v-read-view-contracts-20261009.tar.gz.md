# Carry returned read views through scalar-return callers: historical evidence

Raw: `results/v-read-view-contracts-20261009.tar.gz`. Original key data: [v-read-view-contracts-20261009.tar.gz.001.csv](v-read-view-contracts-20261009.tar.gz.001.csv), [v-read-view-contracts-20261009.tar.gz.002.csv](v-read-view-contracts-20261009.tar.gz.002.csv), [v-read-view-contracts-20261009.tar.gz.003.csv](v-read-view-contracts-20261009.tar.gz.003.csv).
[Source/schema extract](v-read-view-contracts-20261009.tar.gz.schema.csv) preserves all four original tables,
actual saved writers/consumers, small saved JSON and the previous analysis's
technical observations. This review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Carry returned read views through scalar-return callers | Unmeasured for original Linux functions; saved WK attribution pending | Saved v_read_view_consumer: 4,096 paired native/eBPF KVM cases, zero differences across six words; eleven globals independently accepted, 201 processed instructions. Baseline rejects scalar access |

## Current result and open problems

Compiler base `480d7d97` plus the returned-read-view caller rule; other stages frozen from WK `151459`. Saved profile changes describe function/argument interfaces, not admissions. Both repaired and baseline `kstrtoull`, `_kstrtoull`, `_parse_integer_fixup_radix` and `strstr` compile: no isolated compilation gain. Core execution and original-function admission remain unmeasured. Pointer and decoded integer call results retain read-only views; downstream reads are checked. Writes, escapes, atomics and unknown calls remain excluded. The archived comparison uses separate native/eBPF KVM guests with four vCPUs on execution image #108 (`7ed99443…`), distinct from canonical WK. Baseline rejects `R6 invalid mem access scalar`. The source/schema CSV preserves complete small summary/profile/core JSON, guest outcomes and previous technical observations; its independent saved-payload comparison agrees with the reported pair. Original compiler identities, commands and failed attempts remain in the linked key extracts. The [V history](../2026-10-10-v-verifier-rounds.md) retains the historical pending scope.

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

Both unnamed table-schema holds are resolved; the two explicit-header tables also retain source evidence. Raw remains until this analysis
and every companion CSV are pushed. Earlier positional observations remain
alongside the named recovery.
