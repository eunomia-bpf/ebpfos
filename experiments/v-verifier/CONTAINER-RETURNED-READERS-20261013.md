# Preserve checked returned member views

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Prove the existing read/returned-address graph before selecting a nominal container contract; reads use checked helpers and returned bits carry no pointer authority | Pending WK; four further regression interfaces select address-word packets | Corrected typed-slot control: 2,048 separate-native pairs, zero differences; baseline caller rejects |

One scoped check retains ten regression roots and twelve actual reader callees.
Four interfaces change: array/insn-array/per-CPU-array lookup and auxiliary match.
Five further roots satisfy the previous reader rule with their real callees;
`internal_container_klist_get` retains its write/provenance obligation.
No per-CPU lowering or kernel code changes. Whole-image acceptance remains WK's.

Generic container controls and the address-ABI suite pass, including changed-body,
write/escape, unknown-call and narrow-roundtrip refusals; both older family modes
keep their instructions. Ten globals verify at 614 processed instructions;
baseline rejects at 81, zero BPF executions. A diagnostic missing the production
pointer-result ABI first rejects at 84; corrected staging preserves that failure.
The initial `word *` pointer-slot alias was source-invalid; its matching pairs
are diagnostics only. The corrected native control loads `struct rb_node *` slots.
LLVM 18.1.3; L1 `11d33b167c3e`, native `b068d04e3e74`; unchanged limits.
[CSV](CONTAINER-RETURNED-READERS-20261013.csv) cites compressed raw
`results/v-container-returned-readers-20261013/{raw,corrected}.tar.gz`. No full run or original
load loop was launched.
