# Read-address ABI before loop callbacks

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Convert closed read-address graphs before callback storage and nominal BTF recovery | Five scoped regression recoveries; containing WK pending | 2,048 separate-native KVM pairs, zero differences; 1,902 distinct results |

Same-image baseline → candidate processed instructions:
`is_free_buddy_page` 34 → 310; `set_ps_flags` 7 → 372;
`parse_header` 36 → 762; `array_map_meta_equal` 7 → 2,498;
`power_supply_batinfo_ocv2cap` 29 → 4,343.
The buddy-page, five-body map-metadata and two-body battery-table chains retain
real callees. Already-admitted callees receive no new credit. Final pipeline
ELFs match the first three loaded candidates; originals were never executed.

The existing scalar conversion preserves source NULL checks, widths and
volatile reads. Checked read helpers grant no writable pointee. No new
contract, KOperation, kernel/per-CPU change or budget. Packet/reader controls
pass. Read outlining alone recovered none; stale decoded-read exclusions were
corrected while retaining numeric stores/calls and source-description checks.

The representative loop-reader executes separately on L1 `533673dfcfd0` and
native Linux `b068d04e3e74`. Its result includes the read byte, comparison,
chosen view and length; the earlier length-only matches are excluded.

**VMA remains unresolved:** callbacks151/152 last reject scalar parent/child
reloads at instruction12 before rotate. No BusyBox/full-image gain is claimed.

[CSV](READ-ABI-BEFORE-LOOPS-20261013.csv) cites compressed raw
`results/v-read-before-loop-20261013/` and
`results/v-read-forwarding-regression-20261013/`, including failed diagnostics,
exact selected sources, recipes and artifacts. LLVM18.1.3; WK measures adoption.
