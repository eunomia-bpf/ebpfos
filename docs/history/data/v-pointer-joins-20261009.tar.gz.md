# Typed local pointer joins and incoming copies: historical evidence

Raw: `results/v-pointer-joins-20261009.tar.gz`. Original key data: [v-pointer-joins-20261009.tar.gz.001.csv](v-pointer-joins-20261009.tar.gz.001.csv), [v-pointer-joins-20261009.tar.gz.002.csv](v-pointer-joins-20261009.tar.gz.002.csv), [v-pointer-joins-20261009.tar.gz.003.csv](v-pointer-joins-20261009.tar.gz.003.csv), [v-pointer-joins-20261009.tar.gz.004.csv](v-pointer-joins-20261009.tar.gz.004.csv), [v-pointer-joins-20261009.tar.gz.005.csv](v-pointer-joins-20261009.tar.gz.005.csv).
[Source/schema extract](v-pointer-joins-20261009.tar.gz.schema.csv) preserves both copies of all four original tables,
actual saved writers/consumers, small saved JSON and the previous analysis's
technical observations. This review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Typed local pointer joins and incoming copies | No per-rule Linux gain measured; final v_local_read_slots control admitted | Final separate KVM native/BPF comparison matches; failed initial and old-type-pass baseline retained |

## Current result and open problems

The saved whole-source comparison adds checked read graphs and one writer extent for vms_complete_munmap_vmas; both selected core versions compile, with no fresh core stock load. Prior WK named rows retain nullable-pointer refusals, unchecked linked-type failures and assembly/call barriers, not new admissions. Initial assignment-marker recognition was missing and the BPF control rejected; the final control admits and completes its comparison. An old type plugin on the final control still rejects nullable memory. Local-slot and incoming-copy exclusion tests are host diagnostics, including partial/outside/dynamic/untyped, owned/RCU/const and atomic constraints. Actual compiler base da5d495e, frozen other stages WK 181325, LLVM 18.1.3 and separate historical Image #108 (SHA 7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b) remain distinct from current canonical WK. [V history](../2026-10-10-v-verifier-rounds.md) retains the original repair narrative; this review makes no kernel/verifier change or execution claim.

Saved final case values: [v-pointer-joins-20261009.tar.gz.cases-native.csv](v-pointer-joins-20261009.tar.gz.cases-native.csv), [v-pointer-joins-20261009.tar.gz.cases-bpf.csv](v-pointer-joins-20261009.tar.gz.cases-bpf.csv). Source/compiler identities, commands and failed attempts remain in CSV.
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

All table-schema notes are resolved; earlier positional observations remain beside the named recovery. Another lane removed raw after the actual age cutoff and after this analysis and all then-linked CSVs were pushed (pre-deletion commit `72534a4f`, retirement `4d9fad4df`). M2 observed the published deletion and reconciled availability; it did not delete this archive. Historical raw paths identify the original run, with no rerun claimed.
