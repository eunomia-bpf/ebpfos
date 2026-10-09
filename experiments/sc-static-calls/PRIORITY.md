# SC call barriers, ranked against CORE.md

WK 121314 graph and M2's fixed CORE membership from WK 091650: **2,081 core image members /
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
APIC read separately blocks **8,920 compiled functions** in WK;
`ktime_get_with_offset` blocks **8,915**. These two compiler hubs are the
current priority, before further index work. The clock failure is the open
`clocksource.read` target set, not clock arithmetic. Exact optimized local address declarations resolve 2,832 unassigned effects,
including 261 CORE sites in 136 writers; 116 existing uncertain records are
refined, including three CORE sites. No new write sites. Known targets, source field/caller identities,
prototypes and dispatches were unchanged at that step. The new producer rule
widened dependencies; this table remains the frozen ranking until WK publishes
the next graph.
Unknown values and additional writers remain on affected fields. Global
unknown writes still block both sets.
The retained-pointer storage candidate closes neither set and fails two
source-effect coverage checks; it is deferred. Inspection of the 49 existing
allocation/scheduler sites confirms that child-node spans need containing
object provenance on every incoming path, beyond additional storage views.
Random-number families are
left for later: their diagnostic sites have no CORE members.

Raw: `results/sc-ambiguous-write-domains-20261009.tar.gz:priority/`:
C++ projections, input evidence, ranked JSON/TSV, frozen graph and report script.
M2's original SCC tool passes **68,370** independent root membership checks;
337 static binding owner sets come from actual WK graph edges.
Inputs: `results/wk-20261009T121314Z/functions.tsv.gz` and
`results/m2-core-wk-091650-20261009.tar.gz`. No new census or canonical copy.

WK 151459 updates the compiled-function hub counts above; admission losses are
V, none SC. The complete-record producer rule recovers 116 tracepoint keys and
1,018 field target entries, retaining their writer dependencies. Neither
leading binding closes; full WK acceptance and differential execution remain
pending. Evidence: `results/sc-hub-binding-effects-20261009.tar.gz`.

The source-object pairing rule removes exactly 95,790 cross-object iterator
edges across 310 tracepoint bindings. Own iterators, probe candidates, update
writers, prototypes and unknown effects remain. Neither APIC read nor clock
read closes; all 20,122 unassigned writes remain. WK's next graph must update
this frozen ranking. Raw: `results/sc-paired-source-updates-20261009.tar.gz`
(`comparison.json`, `source-coverage.json`).
