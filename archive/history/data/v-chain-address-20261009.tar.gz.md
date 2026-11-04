# Chained read addresses and ignored forwarding: historical evidence

Raw: `results/v-chain-address-20261009.tar.gz`. Original key data: [v-chain-address-20261009.tar.gz.key.csv](v-chain-address-20261009.tar.gz.key.csv).
[Source/schema extract](v-chain-address-20261009.tar.gz.schema.csv) preserves both snapshots' four original tables,
actual saved writers/consumers, small saved JSON and the previous analysis's
technical observations. This review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Chained read addresses and ignored forwarding | Unmeasured; no Linux-function/WK credit | Saved KVM `six_pointer_offsets` and `six_forwarded_unused`: each 4096 paired cases, zero differences. |

## Current result and open problems

The verified address cohort retains argument type checks, reader slots, body rechecks, forwarding in both module orders, logical/callback ABI, linker pointer/record mismatch refusals and unused operand effects. Packet controls preserve unsupported shapes/native code while refusing tail width/extension mismatches. Cohorts explicitly decline stock admission credit. Offset and forwarding controls use separate input ranges; the offset record has no BPF bitcode path, so that input identity remains unknown. Linux source-export/CORE execution and rule-attributed WK gains remain unmeasured.

Saved guest comparisons use LLVM 18.1.3 and historical image SHA-256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`;
plugin and source identities, commands and failed attempts remain in CSV.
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

DA retired the raw after this analysis and every companion CSV were pushed
(`a94375c7`), as recorded in [INDEX](INDEX.md). Historical paths identify the
original run. Named schema recovery resolves the earlier positional holds.
No new execution is claimed.
