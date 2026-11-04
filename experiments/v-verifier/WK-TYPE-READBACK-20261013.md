# Completed type readback

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Checked enclosing reader/returned-view ABI and late writer selection | 21/24 regression roots recover; three callers still reject | [Reader](CONTAINER-READERS-20261013.md), [returned view](CONTAINER-RETURNED-READERS-20261013.md), [writer](LATE-ENCLOSING-WRITERS-20261013.md): each 2,048 separate-native pairs, zero differences |
| User-address caller inputs | 17/40 repaired roots recover | [2,048 pairs, zero differences](USER-ADDRESS-CALLERS-20261013.md) |
| Required bounded memory: reads / stores / alternative branches | Gains 3 / 1 / 1; read cohort also loses three | [Read](REQUIRED-MEMORY-20261013.md), [store](REQUIRED-MEMORY-STORES-20261013.md), [branch](PATH-REQUIRED-MEMORY-20261013.md): each 2,048 pairs, zero differences |
| Read-only object arguments | 0/8 changed interfaces recover | [2,048 pairs, zero differences](READ-ONLY-OBJECT-ARGUMENTS-20261013.md) |
| VMA enclosing-object path | 0 in completed WK; corrected scoped entry admits leaf only | Original differential pending; real callers reject |

These are named cohort movements between WK `084455Z` and `140427Z`,
**43 distinct gains and three losses**, not isolated causal rule deltas.
Multiple compiler changes contribute to WK's headline +46 own-body admissions.
The three read-cohort losses are `extract_package`, `kthread_probe_data`, and
`timer_list_next`. The four new NULL-to-trusted regressions (`root_dev_setup`,
`set_trace_boot_clock`, `set_cmdline_ftrace`, `acpi_backlight`) all stop at the
first zero-padding load KOperation in `strscpy`; none is on the VMA caller path.
[The generic footprint repair](INSTRUCTION-READER-REGRESSIONS-20261013.md)
subsequently recovers all four in scoped KVM; containing WK remains pending.

**VMA still stops:** completed WK rejects rotate beyond `rb_node` at +24;
callback 151 rejects nullable input at instruction 9; callback 152 rejects its
scalar child at 12. That frozen run predates the VMA repairs. The newer
[three-object scoped check](VMA-REAL-CALLERS-20261013.md) admits rotate at 87
processed instructions, while both real callers reject scalar reloads at 12.
No real-caller closure or original execution is established.

[CSV](WK-TYPE-READBACK-20261013.csv) retains the earlier `025513Z` readback and
cites selected tables plus seven saved receipts in
`results/v-container-boundary-readback-20261013/wk-140427/`.
[WK's completed analysis](../../archive/history/wk-runs/wk-20261013T140427Z.md)
records LLVM 18.1.3, image `533673dfcfd0`, unchanged limits. This readback invokes
zero compilers or KVM guests; earlier host/raw evidence remains in `raw.tar.gz`.
