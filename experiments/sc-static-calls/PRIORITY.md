# SC call barriers, ranked against CORE.md

WK 212020 graph with frozen CORE membership: **2,081 core image members / 21,462 image roots**.
Each count is a distinct root reaching an unresolved owner; sets overlap.
M2’s existing reachability code re-ran on WK’s recorded graph. Earlier C++
source-site projections remain; mixed open/closed indirect owners can overcount
sites. Counts are overlapping dependencies, not predicted admission gains.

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

**First priority:** APIC read blocks **8,923 compiled closures** in WK 212020;
`ktime_get_with_offset` blocks **8,918** through open `clocksource.read`.
Clocksource has five observed targets; uncertain writes keep both bindings
open. WK reports no SC admission regressions.

The earlier saved graph reaches `__wait_rcu_gp` from **1,485 core / 14,345 image roots**. Its
immutable-array specialization dispatches to both initializer targets using
native prototype **5517**, with source and publication dependencies retained;
the public body stays open. No BTF VAR is guessed. Admission remains pending.
Raw: `results/sc-private-callback-dependencies-20261009.tar.gz`.

Indexed native array effects removed four allocator unknown writes (**11 → 7**)
and added complete domains to four already classified data writes. Callback
effects and **263 native pointer identities** are preserved. Complete native
alternatives and empty-member intervals supply effects only; unknown inputs,
layout drift, changed strides and overruns still supply no schema, bounds or
pointer authority. Both leading bindings remain open. Details and controls:
[STATUS.md](STATUS.md), `results/sc-array-member-effects-20261010.tar.gz`.

Raw: `results/sc-ambiguous-write-domains-20261009.tar.gz:priority/` contains the
frozen root ranking; `results/sc-source-pointer-storage-20261009.tar.gz` the
49 source-flow inspections; `results/sc-paired-source-updates-20261009.tar.gz`
the installed pairing rule; `results/sc-returned-write-domains-20261009.tar.gz`
contains `summary.json`, `comparison.json` and `lost-scopes.json`.
Earlier interval checks: `results/sc-hub-key-uses-20261009.tar.gz`.

Focused core writes still unresolved: `__dequeue_entity` **19**,
`reclaim_list_global` **16**, `__free_one_page` **12**,
`get_page_from_freelist`, `__rmqueue_pcplist`, `try_to_claim_block` **7 each**.
The private page argument retains its native prototype; source inputs, rather
than a missing parameter contract, prevent closing its effects. NULL arms
without an explicit guard remain; APIC NULL definitions require initialization
before use and do not supply return-zero targets. No new rule installed.
Raw: `results/sc-core-container-effects-20261010.tar.gz` (`priority/`,
`baseline-stores.jsonl`, `contracts.log`, `summary.json`, `checks.json`).
