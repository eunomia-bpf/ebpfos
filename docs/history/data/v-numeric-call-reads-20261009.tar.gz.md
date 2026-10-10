# Closed numeric call observations: historical evidence

Raw: `results/v-numeric-call-reads-20261009.tar.gz`. Original key data: [v-numeric-call-reads-20261009.tar.gz.001.csv](v-numeric-call-reads-20261009.tar.gz.001.csv), [v-numeric-call-reads-20261009.tar.gz.002.csv](v-numeric-call-reads-20261009.tar.gz.002.csv), [v-numeric-call-reads-20261009.tar.gz.003.csv](v-numeric-call-reads-20261009.tar.gz.003.csv).
[Source/schema extract](v-numeric-call-reads-20261009.tar.gz.schema.csv) preserves all four original tables,
actual saved writers/consumers, small saved JSON and the previous analysis's
technical observations. This review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Closed numeric call observations | Unmeasured Linux gain; both saved core variants compile | Saved read control: 4,096 native/eBPF pairs, zero differences across six words; baseline rejected. |

## Current result and open problems

Compiler base `d46c16d8` adds closed numeric observations through real callees and extraction; other stages remain WK `151459`. Both `strstr` versions emit BPF. The repair gives its needle an untrusted input contract and replaces the raw byte load with a second checked read. This is compiler output, not a newly admitted or executed Linux body; original-function gain is unmeasured.

The saved `v_read_span_select` control compares lengths 0–31 and equal/different buffers across six result words in separate four-vCPU KVM guests. Four globals are independently accepted; baseline rejects R0 as mem_or_null at subprogram exit. Processed work retains the unchanged verifier limit. Execution uses image #108 (`7ed99443…`), separately identified from WK. Integer result uses are rechecked; reconstruction, stores, unknown calls and integer memory indices remain excluded. Host exclusion/extraction tests grant no stock admission or concurrency proof.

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

Both unnamed table-schema holds are resolved, and explicit-header tables retain source evidence. Shared cleanup removed raw after this analysis and every companion CSV were pushed (commit `73cfba23`). Original positional observations and named recovery remain linked. The key CSV records retirement; no rerun or additional deletion is claimed.
