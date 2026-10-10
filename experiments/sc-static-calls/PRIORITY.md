# SC call barriers, ranked against CORE.md

Frozen WK 121314 graph: **2,081 core image members / 21,462 image roots**.
Each count is a distinct root reaching an unresolved owner; sets overlap.
M2 core membership is unchanged at WK 181325. The next full WK graph must
refresh the ranking after source-object pairing; these are not admission gains.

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

**First priority:** APIC read blocks **8,923 compiled closures** in WK 181325;
`ktime_get_with_offset` blocks **8,918** through open `clocksource.read`.
Clocksource has five observed targets; uncertain writes keep both bindings
open. WK reports no SC admission regressions.

The same saved WK graph places `__wait_rcu_gp` behind **1,485 core /
14,345 image roots**. Its known immutable callback-array input now compiles
to a dispatch over both initializer targets in a focused check; native
prototype **5517**, no guessed BTF VAR. Source inputs and initializer/reader
publication dependencies remain. Admission and closure gains await WK; the
public source body and the two leading bindings remain open. Raw:
`results/sc-private-callback-dependencies-20261009.tar.gz` (`priority.json`,
`summary.json`, focused check and compiler controls).

The leading inspected allocation/scheduler writers are
`get_page_from_freelist` (**7 unresolved stores**) and `__dequeue_entity`
(**19**). Indexed native array fields now retain every complete storage
alternative; empty members no longer fail the complete-span proof. Four
allocator data writes leave the unknown set (**11 → 7**). Previous callback
effects and 263 native pointer identities remain. Unknown inputs, incompatible
layouts and changed strides still supply no record schema; the rule grants
no pointer type or bounds authority. Remaining allocator writes merge NULL
with an erased containing address; scheduler writes still lack containing
record flow through tree links and encoded parent pointers.
Both leading bindings remain open; next full WK acceptance is pending. Raw:
`results/sc-array-member-effects-20261010.tar.gz` (`summary.json`,
`checks.json`, focused checks, frozen compiler sources and compiler controls).

Raw: `results/sc-ambiguous-write-domains-20261009.tar.gz:priority/` contains the
frozen root ranking; `results/sc-source-pointer-storage-20261009.tar.gz` the
49 source-flow inspections; `results/sc-paired-source-updates-20261009.tar.gz`
the installed pairing rule; `results/sc-returned-write-domains-20261009.tar.gz`
contains `summary.json`, `comparison.json` and `lost-scopes.json`.
Earlier interval checks: `results/sc-hub-key-uses-20261009.tar.gz`.
