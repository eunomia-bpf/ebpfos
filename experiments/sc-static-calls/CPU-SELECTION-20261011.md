# Per-CPU selection in call discovery

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve source BTF objects through immediate `this_cpu_ptr` selections; keep field writes and unavailable initializers as source effects | WK pending; two checked CORE bodies retain unresolved callbacks | Compiler controls pass; KVM comparison pending |

Frozen C++ pair: `__schedule` and `finish_task_switch`, canonical IR/BTF
referenced in place, matching queued descriptor image `675d31bd1`.
Three selectors recover their native object types and lose false callback
read/write effects; unknown writer records **13→10**, with every other writer
and both bodies' instructions unchanged. Nine other callback calls remain.
WK's inventory uses the same selector predicate; its compiler check passes.
Unavailable callback initializers remain records for their actual template;
separately initialized objects retain their narrower source summaries.

Both existing compiler suites pass; **74 callback controls**, including 13
selector controls. Wrong layouts supply no source type; callback stores are
retained and an unavailable initializer keeps the callback call unresolved.
Initial mixed stdout/stderr and the first fixture's target-set assertion
failure are retained alongside separate final control output.

Completed WK `002309`: **2,958 own-body / 2,737 closure-complete**; neither
checked body compiled. APIC read/write and clock read block **9,314 / 9,313 /
9,310** compiled closures, overlapping. Those sets remain open. No new image
batch, guest load or execution; admission and closure deltas belong to WK.

[Key data](cpu-selection-20261011.csv). Raw:
`results/sc-percpu-selection-20261011/`, retained as
`results/sc-percpu-selection-20261011.tar.gz`: frozen sources, exact commands,
paired JSON, suite/failed-control logs and saved WK rows. No canonical copies.
