# Latest completed-census source dependency ranking

Raw host projection: `results/wk-open-image-20261018T152115Z/source-dependencies-current/`. This uses all20,965 actual completed verdicts from wk-open-image-20261018T152115Z (compiler95c4f4e871d4) andthe frozen3,558-name checked link union. It performs0 compiler/KVM/link calls;the new03:31 epoch remains pending andis not borrowed. Canonical IR/BTF/images/inventory are read in place.

The canonical original source call graph has45,353 internal edges;counts are transitive,cycle-deduplicated andexclude the missing callee itself. This is a source worklist before normal lowering/inlining anddeclared native boundaries,not a loaded-object dependency count orsource-equivalence proof. Open-boundary dependency-not-compiled remains a separate verdict;outside-original andindirect calls stay unresolved. Counts overlap andcannot predict admissions from one fix.

[Scope counts](counts.csv),[ranked uncompiled callees](uncompiled-callees-01.csv),[remaining ranking](uncompiled-callees-02.csv),[each root](source-functions-01.csv),[blocking-count delta](blocking-delta-01.csv),[readback](readback.csv). Relative tothe October18 source projection,this incorporates the60 additional compiled originals andthe checked live union;it isnot another compilation ornew execution.

- queued_spin_lock_slowpath: 4765 compiled roots / 571 compiled BusyBox roots.
- __do_trace_cap_capable: 4162 compiled roots / 474 compiled BusyBox roots.
- put_dec: 4116 compiled roots / 465 compiled BusyBox roots.
- get_symbol_offset: 4109 compiled roots / 465 compiled BusyBox roots.
- get_symbol_pos: 4109 compiled roots / 465 compiled BusyBox roots.
- kallsyms_expand_symbol: 4109 compiled roots / 465 compiled BusyBox roots.
