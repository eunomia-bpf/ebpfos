# Read-address ABI before loop callbacks

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Convert closed source read-address graphs before callback storage and BTF recovery obscure their interfaces | Four scoped regression recoveries: `is_free_buddy_page`, `set_ps_flags`, `parse_header`, `array_map_meta_equal`; containing WK pending | 2,048 separate-native KVM pairs, zero differences; 1,902 distinct results |

The shared pipeline runs the existing scalar argument conversion before loop
callbacks. Address bits reach independently verified read-only helpers; they
grant no writable pointee. Source NULL checks, volatile reads, widths and real
callees remain. No new contract, KOperation, kernel/per-CPU change or budget.

Same-image paired KVM rejects the baselines at 34/7/36 instructions and admits
the candidates at 310/372/762. `set_ps_flags` retains its real
`is_free_buddy_page` callee. Final product-pipeline ELFs match these three
loaded objects. Original bodies were loaded, never executed.

The follow-up retains all five real bodies in the map-metadata comparison
chain. Its baseline rejects a zero-sized memory argument passed to a 320-byte
callee contract at seven instructions; the pushed rule admits the whole scoped
load at 2,498. WK already admitted the other four callees, so only
`array_map_meta_equal` receives recovery credit. Raw:
`results/v-read-forwarding-regression-20261013/`; originals remain unexecuted.

The existing loop-reader family separately executes on L1 `533673dfcfd0` and
native Linux `b068d04e3e74`; its result includes the byte read, comparison,
selected view and length. An earlier length-only comparison is excluded from
acceptance. Read outlining alone recovered zero bodies. Packet safety controls
and reader controls pass; stale reader expectations were corrected to check
that partial decoded reads preserve numeric stores/calls and still require
source descriptions. Failed checks remain compressed.

**VMA remains unresolved:** its last real-caller checks reject scalar
parent/child reloads at instruction12 before rotate. No closure gain is claimed.

[CSV](READ-ABI-BEFORE-LOOPS-20261013.csv) cites compressed raw
`results/v-read-before-loop-20261013/`, exact recipes, artifacts and diagnostics.
LLVM18.1.3; selected units only. WK owns the next containing full-run delta.
