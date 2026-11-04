# Typed pointer-result source ABI: historical evidence

Raw: `results/v-pointer-return-20261009.tar.gz`. Original key data: [v-pointer-return-20261009.tar.gz.key.csv](v-pointer-return-20261009.tar.gz.key.csv).
[Source/schema extract](v-pointer-return-20261009.tar.gz.schema.csv) preserves both snapshots' four original tables,
actual saved writers/consumers, small saved JSON and the previous analysis's
technical observations. This review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Typed pointer-result source ABI | Unmeasured; no Linux-function/WK credit | Saved KVM `seven_pointer_result`: 4096 paired cases, zero differences; first arguments 128–191. |

## Current result and open problems

The verified pointer-result cohort retains pointer values, executable instructions, extracted return-source types, native code and nonintegral pointer results, and rejects different return records. Separate address/packet regressions retain reader slots, callback/logical ABI, unused effects and pointer/record or width/extension refusals. Cohorts explicitly decline stock admission credit. The comparison has no BPF bitcode path; recorded emitted root and execution observations remain distinct from that missing input identity. Linux source-export/CORE execution and rule-attributed WK gains remain unmeasured.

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
