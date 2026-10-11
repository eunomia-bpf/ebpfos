# SC call barriers, current priorities

WK `145603` graph, ranked with M2's existing SCC tool against the frozen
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

Clock read remains first; firmware operations and PMU callbacks follow.
APIC read/write are the leading static bindings. WK separately ranks their
blocked **compiled** closures at **12,617 / 12,616**, and
`ktime_get_with_offset` at **12,612**. Known targets do not close these sets:
all leading fields retain unattributed writes; APIC also retains unknown key
updates and NULL. The generated BPF-program callable field remains open.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Recompute reach counts for the current graph while retaining frozen root membership | 0; reporting repair, no compiler lowering change | Old reporter refuses the changed graph; M2's four-root traversal and eight independent reverse-group checks agree; no KVM |
| Require the actual flexible-tail span and enclosing views before excluding trace-buffer writes | 0; no relaxation | One canonical CORE body passes LLVM verification and retains 15 unproved stores; other bodies remain unread; no execution |

The refreshed table contains 2,205 open groups (3,529 unresolved sites and
374 incomplete static bindings). The old reporter incorrectly required counts
from an older graph to match the new one. Only its root membership is reused.
The trace-buffer source check finds a four-byte `ring_buffer_event` prefix
with a flexible `u32` tail; selected payload offsets do not establish its
allocation extent. It also retains two writes through a public pointer output.
Its partial source check cannot replace WK's complete writer ledger.

[All ranked groups](priority-145603-20261011.csv),
[checks and scope](priority-145603-checks-20261011.csv).
Raw `results/sc-call-priority-145603-20261011.tar.gz` retains the ranking
receipts, independent checks, scoped C++ query and failed include-path build
followed by its successful retry. Canonical IR/BTF are read in place;
LLVM/Clang 18.1.3. No image compilation round or guest was launched.
[Earlier priority records](../../docs/history/2026-10-11-sc-call-priority-before-refresh.md).
