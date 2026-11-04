# Retained writer entry/layout contracts: historical evidence

Raw: `results/v-entry-tags-20261009.tar.gz`. Original key data: [v-entry-tags-20261009.tar.gz.key.csv](v-entry-tags-20261009.tar.gz.key.csv).
[Source/schema extract](v-entry-tags-20261009.tar.gz.schema.csv) preserves both snapshots' four original tables,
actual saved writers/consumers, small saved JSON and the previous analysis's
technical observations. This review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Retained writer entry/layout contracts | Unmeasured; no Linux-function/WK credit | Saved KVM `v_retained_writer`: 4096 paired cases, zero differences; first arguments 256–271. |

## Current result and open problems

The host cohort records writer/layout inclusion and exclusion contracts, unchanged source NULL handling, idempotence, both module orders and extracted-body rechecking. The saved CORE byte comparison leaves executable bytes unchanged and explicitly reports source execution false and WK pending. The guest control tests the representative root, not the Linux CORE writer. Original WK rows remain compiled but unadmitted.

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

Raw removed after this analysis and its CSV were pushed (commit `e76bf8a1`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
