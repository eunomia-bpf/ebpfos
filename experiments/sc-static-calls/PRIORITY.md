# SC call barriers, current priorities

WK `235356` graph, ranked with M2's existing SCC tool against the frozen
**1,928 CORE.md members / 21,462 historical image roots**. Each root counts
once; sets overlap. These are source dependency counts, not admissions or
an estimate of gain. WK's admission denominator remains 20,965 originals.

| Binding / value source | CORE roots blocked | Image roots blocked |
| --- | ---: | ---: |
| `struct clocksource.read` | 1592 | 14927 |
| `struct fwnode_operations.get_parent` | 1591 | 14914 |
| `struct fwnode_operations.put` | 1591 | 14907 |
| `struct pmu.pmu_enable` | 1590 | 14902 |
| `struct pmu.pmu_disable` | 1590 | 14901 |
| `__SCK__apic_call_read` | 1586 | 14909 |
| `__SCK__apic_call_write` | 1586 | 14908 |
| `struct bpf_prog.bpf_func` | 1586 | 14894 |

APIC read/write take priority under the coordinator's current hub assignment;
clock read follows. Firmware and PMU callbacks retain the source ranking above.
APIC read/write are the leading static bindings. WK `235356` separately ranks
their blocked **compiled** closures at **12,631 / 12,630**, and
`ktime_get_with_offset` at **12,626**. Known targets do not close these sets:
all leading fields retain unattributed writes; APIC also retains unknown key
updates and NULL. The generated BPF-program callable field remains open.

Unknown source writers also need attribution before these binding sets can
close. Rank their own source reach, rather than their number of stores:

| Source writer | Retained writes | CORE reach | Image reach |
| --- | ---: | ---: | ---: |
| `widen_string` | 3 | 1615 | 14923 |
| `string_nocheck` | 1 | 1614 | 14922 |
| `number` | 9 | 1609 | 14917 |
| `desc_read` | 2 | 1597 | 14915 |
| `__mod_zone_page_state` | 1 | 1595 | 14905 |
| `mtree_range_walk` | 8 | 1594 | 14914 |

Formatting/output storage now leads the writer work order. These counts do
not estimate admission gains: any remaining unattributed write can still
modify a binding outside the writer's own closure. No source effect is dropped.
The full extract retains 8,013 writer/reason groups totaling 21,783 writes.
`put_dec_trunc8` and `put_dec_full8` now have no retained unknown writes.

WK's active `032234` compilation checkpoint adds SC's `__const_udelay` refusal
blocking **12,427 compiled roots**; APIC read/write reach 12,431/12,412 there.
These compilation-phase counts differ from completed load counts. Fourteen
compilation losses have zero prior admitted bodies or complete closures;
their new target-set refusals still require repair.
[WK named checkpoint/CSV](../../docs/history/wk-runs/wk-20261012T032234Z-compiler-context-readback.md).

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Refresh saved call/writer ranking with M2's existing tool | 0; reporter only | Four forward checks and nine independent reverse-writer checks pass; no new guest |
| Descriptor NULL-edge candidate, withdrawn | None measured; actual stores unchanged | Eleven-body paired host analysis agrees; no KVM |
| Retain protected CALL inputs and callee effects | WK pending; no admission claimed | Three actual bodies: six inputs recovered, two duplicate writers removed, six callee stores unchanged; [analysis/CSV](PROTECTED-CALL-EFFECTS-20261012.md) |
| Record native fields behind unresolved key updates | 0; diagnostic only | Four sites retain their key sets/reasons and name two native fields; three bodies unchanged; [analysis/CSV](UPDATE-KEY-FIELDS-20261012.md) |

The 2,205 call groups (3,529 unresolved sites / 374 incomplete static bindings)
are byte-identical to the prior call-ranking extract. No SC-owned admission
regression appears; the unresolved-call barrier still stops 2,189 originals.
[WK analysis and key CSV](../../docs/history/wk-runs/wk-20261011T235356Z.md).

[Call groups](priority-235356-20261012.csv),
[writer groups](writer-priority-235356-20261012.csv),
[independent checks](priority-235356-checks-20261012.csv),
[scoped analysis/CSV](NULL-POINTER-PATHS-20261012.md).
Raw `results/sc-null-pointer-paths-20261012T042833Z.tar.gz` retains the reader,
checks and receipts. Saved WK/M2 reports and selected source bodies were read;
no whole-image compiler round, canonical asset copy or guest was launched.
