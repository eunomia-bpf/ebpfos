# SC call barriers, ranked against CORE.md

WK 212020 graph: **2,081 core image members / 21,462 image roots**.
M2's existing reachability tool counted distinct roots reaching recorded open
owners. Sets overlap; earlier C++ site projections can overcount owners with
mixed open/closed calls. These are priorities, not predicted admissions.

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

**First priority:** APIC read blocks **8,895 compiled closures**;
`ktime_get_with_offset` blocks **8,890** through open clock read.
No SC-owned admission regressions in completed WK 001808.

| Observed target | WK 001808 next barrier |
| --- | --- |
| `native_apic_mem_read`, `noop_apic_read` | Closure-complete |
| `read_tsc` | Closure-complete |
| `acpi_pm_read` | Port I/O `IN32rr` lowering (P) |
| `read_hpet` | Segmented `MOV32rm` needs typed CPU/context storage (U) |
| `dummy_clock_read` | Unresolved `local_clock` dependency |
| `jiffies_read` | External `.data..cacheline_aligned` section |

Unknown update destinations, unknown writes and NULL initialization keep APIC
open despite its two observed targets being admitted. Closing clock's target
set still leaves four target dependencies unfinished. APIC NULL definitions
require initialization before use; they supply no return-zero target.

Focused source-effect checks preserve **217 store / 587 pointer-value rows**,
including **126 nonzero native identities**. Unresolved stores: scheduler 19,
reclaim 16, page free 12, allocator 11/9/10 (**77 total**). Requiring source
array-index bounds reopens nine unsafe data exclusions. Complete native
alternatives, source bounds and empty intervals constrain effects; unknown
inputs, changed layouts/strides, overruns and unguarded NULL arms supply no
pointer authority. Both leading target sets remain open.

Completed WK 001808: **2,813 own-body / 2,605 closure-complete**. Its
53 admission losses classify as U/V under WK's cause tool; none is SC-owned.
The new producer rule awaits the next round. Raw replay:
`results/sc-wk-hubs-20261010.tar.gz` (summary, losses, target verdicts).

Two RCU callback stores in the tracepoint registration writer now resolve to
`struct callback_head.func`, with compatible target prototypes; eight other
stores are unchanged. The type walk follows the first flexible-tail record
without inferring capacity. Raw: `results/sc-hub-source-20261010.tar.gz`
(`delta.json`, `summary.json`, controls). Both leading bindings remain open;
no predicted immediate gain, WK acceptance and KVM differential pending.
Earlier local-address repair: `results/sc-key-escape-20261010.tar.gz` (two of
67 hub rows changed; 804 core rows unchanged). APIC's external key's visible
users do not prove exclusivity.

Raw ranking: `results/sc-core-container-effects-20261010.tar.gz` (`priority/`).
Target replay: `results/sc-hub-verdicts-20261010.tar.gz`
(`bindings.json`, `verdicts.json`, `hubs.json`, `checks.json`, `check.py`).
Source checks: `results/sc-integer-address-erasure-20261010.tar.gz`
(numeric address-origin repair; all 804 focused rows unchanged);
`results/sc-array-index-effects-20261010.tar.gz`;
`results/sc-indexed-code-erasure-20261010.tar.gz`;
`results/sc-array-member-effects-20261010.tar.gz`.
Earlier immutable-array specialization and compiler controls: [STATUS.md](STATUS.md),
`results/sc-private-callback-dependencies-20261009.tar.gz`.

[Full report](../../docs/history/2026-10-10-sc-static-calls-rounds.md#key-escape-priority-before-condensation). [Audit](../../results/docs-cleanup-sc-key-escape-priority-20261010.tar.gz).
