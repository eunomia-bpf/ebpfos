# Saved read calls preserve source extent: historical evidence

Raw: `results/v-saved-read-calls-20261009.tar.gz`. Original key data: [v-saved-read-calls-20261009.tar.gz.001.csv](v-saved-read-calls-20261009.tar.gz.001.csv), [v-saved-read-calls-20261009.tar.gz.002.csv](v-saved-read-calls-20261009.tar.gz.002.csv), [v-saved-read-calls-20261009.tar.gz.003.csv](v-saved-read-calls-20261009.tar.gz.003.csv), [v-saved-read-calls-20261009.tar.gz.004.csv](v-saved-read-calls-20261009.tar.gz.004.csv).
[Source/schema extract](v-saved-read-calls-20261009.tar.gz.schema.csv) preserves both copies of all four original tables,
actual saved writers/consumers, small saved JSON and the previous analysis's
technical observations. This review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Saved read calls preserve source extent | Whole-image gain unmeasured; representative globals admitted only | Final separate stock KVM comparison: 4,096 native/eBPF pairs, zero differences; initial name query and baseline refusal retained |

## Current result and open problems

The whole-image writer comparison adds one profile for `set_default_d_op` with extent 1280; its before/after executable sections are identical and stock admission was not measured. Saved prior WK rows reject that body on nullable memory while `d_op_flags` is admitted/closed. Source/callee and changed-definition exclusions are host diagnostics, not admissions. The initial guest load admits the representative globals but the harness queries a plain name after BTF encoding, so no comparison completes; the final harness uses the actual BTF FUNC name. The same source/stages/image with only the old type pass rejects nullable memory. Image #108 is the separate historical oracle, SHA `7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`; compiler base `f4c71ab5`, other stages frozen from WK `181325`, LLVM 18.1.3. No kernel function was independently loaded by this review; current WK attribution and boot remain separate.

Source/compiler identities, commands and failed attempts remain in CSV.
Host replay, source inventories and artifact/ELF classifications are build
diagnostics, with no boot/BusyBox or concurrency proof. Original large lists
retain their selected counts/distributions; repeated log lines retain
occurrence/first-last information rather than full repetition order.

Actual saved cases and source: [v-saved-read-calls-20261009.tar.gz.cases-native.csv](v-saved-read-calls-20261009.tar.gz.cases-native.csv), [v-saved-read-calls-20261009.tar.gz.cases-bpf.csv](v-saved-read-calls-20261009.tar.gz.cases-bpf.csv), [v-saved-read-calls-20261009.tar.gz.control.csv](v-saved-read-calls-20261009.tar.gz.control.csv). This review independently matches every final native/eBPF case; no new execution.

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
