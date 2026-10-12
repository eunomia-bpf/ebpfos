# SC call barriers, current priorities

WK `175901` graph, ranked with M2's existing SCC tool against the frozen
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
APIC read/write are the leading static bindings. WK `210138` separately ranks
their blocked **compiled** closures at **12,631 / 12,630**, and
`ktime_get_with_offset` at **12,626**. Known targets do not close these sets:
all leading fields retain unattributed writes; APIC also retains unknown key
updates and NULL. The generated BPF-program callable field remains open.

Unknown source writers also need attribution before these binding sets can
close. Rank their own source reach, rather than their number of stores:

| Source writer | Retained writes | CORE reach | Image reach |
| --- | ---: | ---: | ---: |
| `put_dec_trunc8` | 4 | 1615 | 14931 |
| `widen_string` | 3 | 1615 | 14923 |
| `string_nocheck` | 1 | 1614 | 14922 |
| `put_dec_full8` | 4 | 1611 | 14927 |
| `number` | 9 | 1609 | 14917 |
| `desc_read` | 2 | 1597 | 14915 |

Formatting/output storage now leads the writer work order. These counts do
not estimate admission gains: any remaining unattributed write can still
modify a binding outside the writer's own closure. No source effect is dropped.
The full extract retains 7,419 writer/reason groups totaling 19,538 writes.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Rank saved unknown writers by CORE/image reach using M2's existing tool | 0; reporter only, call target sets unchanged | Four forward checks and eight independent reverse-writer checks pass; no new guest |
| Read back WK's next complete run | No isolated SC credit; mixed run gains 34 own-body / 31 closure-complete, zero losses | WK's KVM admission; entries not executed, differential pending |

The 2,205 call groups (3,529 unresolved sites / 374 incomplete static bindings)
are byte-identical to the prior call-ranking extract. No SC-owned admission
regression appears; the unresolved-call barrier still stops 2,189 originals.
[WK analysis and key CSV](../../docs/history/wk-runs/wk-20261011T175901Z.md).

[Call groups](priority-175901-20261011.csv),
[writer groups](writer-priority-175901-20261011.csv),
[independent checks](priority-175901-checks-20261011.csv).
Raw `results/sc-wk-175901-call-effects-20261011.tar.gz` retains the reporter,
receipts, failed indentation/schema reads and successful corrections, checks
and input hashes. Only saved WK/M2 reports were read; no compiler round,
canonical asset copy or guest was launched. The prior trace-buffer check and
ranking repair remain in `results/sc-call-priority-145603-20261011.tar.gz`,
with [their key data](priority-145603-checks-20261011.csv).
