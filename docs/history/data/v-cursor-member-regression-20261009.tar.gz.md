# Preserve non-null memory through constant offsets and pointer joins: historical evidence

Raw: `results/v-cursor-member-regression-20261009.tar.gz`. Original key data: [v-cursor-member-regression-20261009.tar.gz.001.csv](v-cursor-member-regression-20261009.tar.gz.001.csv), [v-cursor-member-regression-20261009.tar.gz.002.csv](v-cursor-member-regression-20261009.tar.gz.002.csv), [v-cursor-member-regression-20261009.tar.gz.003.csv](v-cursor-member-regression-20261009.tar.gz.003.csv).
[Source/schema extract](v-cursor-member-regression-20261009.tar.gz.schema.csv) preserves all four original tables,
actual saved writers/consumers, small saved JSON and the previous analysis's
technical observations. This review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Preserve non-null memory through constant offsets and pointer joins | Historical WK `181325` restores `proc_pid_arch_status`; no isolated rule delta or new admission here | Saved `v_cursor_member_outputs`: 4,096 paired native/eBPF KVM cases, zero differences; both globals independently accepted. Earlier variants reject; stock out-of-object negative remains rejected |

## Current result and open problems

Compiler base `6b4b2c09` plus the memory-call-contract repair; other lowering binaries frozen from WK `151459`. The archived summary still says admission pending; the later [V history](../2026-10-10-v-verifier-rounds.md) confirms caller recovery in mixed WK `181325`, without isolated attribution. The second `seq_put_decimal_ull` caller shares this repair/evidence but its callee still rejects. Core execution remains unmeasured. Completed control uses four vCPUs on execution image #108 (`7ed99443…`), distinct from the canonical WK image. Old checker rejects `buffer + 8`; dynamic nullable arguments remain excluded. Initial invalid-register diagnostics and earlier rejected differential variants remain in the original extracts; only `differential-complete` supplies the saved paired result. The source/schema CSV independently compares its saved native/eBPF payloads and preserves each earlier guest outcome. The out-of-object negative is not executed.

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
