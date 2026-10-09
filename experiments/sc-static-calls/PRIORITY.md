# SC call barriers, ranked against CORE.md

WK 091650 graph and M2's matching CORE membership: **2,081 core image members /
21,462 image roots**. Counts are distinct roots reaching an unresolved owner;
sets overlap and do not predict admissions. Indirect sites are current C++
source-field reports; static owners are actual graph edges to open bound entries.

| Binding / value source | Core roots | Image roots |
| --- | ---: | ---: |
| `struct clocksource.read` | 1,491 | 14,389 |
| `struct fwnode_operations.get_parent` | 1,490 | 14,367 |
| `struct fwnode_operations.put` | 1,490 | 14,364 |
| `struct pmu.pmu_enable` | 1,489 | 14,353 |
| `struct pmu.pmu_disable` | 1,489 | 14,352 |
| `struct regex.match` | 1,489 | 14,349 |
| `struct fwnode_operations.get` | 1,488 | 14,352 |
| `struct event_command.count_func` | 1,488 | 14,348 |
| `struct event_command.trigger` | 1,488 | 14,348 |
| `struct pmu.del` | 1,488 | 14,348 |
| `struct wait_queue_entry.func` | 1,486 | 14,349 |
| `__SCK__apic_call_read` | 1,485 | 14,368 |

Clocksource has five observed targets; writer effects keep the set open.
APIC read separately blocks **8,681 compiled functions** in WK;
`ktime_get_with_offset` blocks **8,676**. These two compiler hubs are the
current priority, before further index work. The clock failure is the open
`clocksource.read` target set, not clock arithmetic. Native SysV varargs
descriptor effects resolve 25 CORE writer sites; known target/prototype/dispatch
projections are unchanged. Global unknown writes still block these sets.
Random-number families are
left for later: their diagnostic sites have no CORE members.

Raw: `results/sc-register-state-effects-20261009.tar.gz:priority/`:
C++ projections, input evidence, ranked JSON/TSV, frozen graph and report script.
M2's original SCC tool passes **68,370** independent root membership checks;
337 static binding owner sets come from actual WK graph edges.
Inputs: `results/wk-20261009T091650Z/functions.tsv.gz` and
`results/m2-core-wk-091650-20261009.tar.gz`. No new census or canonical copy.
