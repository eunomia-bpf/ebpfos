# Instruction-effect discovery preserves metadata

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Read existing instruction-effect tags without registering absent kinds | 0 predicted; target sets unchanged, WK acceptance pending | Not run; both compiler suites pass |

The shared function-ID and memory-footprint readers changed discovery output
when an ordinary assembly call carried unrelated metadata, or a described
operation had no memory footprint. Both baseline controls add an unused kind
and change bitcode while returning no fact. The repaired controls preserve
bitcode. Eight new controls retain absent, malformed and valid-fact behavior;
all **61 callback controls / 108 frame-address checks** pass.

Paired C++ queries materialize only `__schedule`, `ktime_get_with_offset` and
`tracepoint_probe_unregister` from canonical IR. All **629 call effects** match;
the baseline adds one unused kind (**43 → 44**), the fix adds none (**43 → 43**).
Every other frozen compiler source file is identical between arms. No source
instruction, target, prototype, memory permission or verifier limit changes.

Completed WK `002309` remains **2,958 own-body / 2,737 closure-complete**.
APIC read/write and the clock path block **9,314 / 9,313 / 9,310** compiled
closures (overlapping sets). Their unresolved updates and memory writes remain
the leading call prerequisites; this serialization repair claims no gain.

[Key CSV](effect-lookup-20261011.csv). Raw `results/sc-effect-lookup-20261011/`,
retained as `results/sc-effect-lookup-20261011.tar.gz`: frozen sources, failed
and repaired bitcode controls, scoped queries, saved WK rows and compiler logs.
Canonical IR/BTF/images are read in place; no full-image run or KVM execution.
