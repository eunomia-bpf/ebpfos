# Erased callback producers

| Group | Size | Rule | Functions newly admitted | Differential test |
|---|---:|---|---:|---|
| BTF-associated tracepoint iterators | 310 (178 greedy_80) | Retain exact erased-field producers/copies and union ordinary value flow | 0; prototypes and registration effects remain open | Not run; 9 new controls, existing memory suite and 11 unchanged plugin calls pass |

The whole group is checked with 1123 materialized definitions and 52
recorded registration interfaces/callers. `19885` definitions remain
unread; IR operands and attributes are unchanged. The graph adds 77,500
positive call-target edges, removes none, and retains 654 known
functions in `tracepoint_func.func`. No missing prototype is inferred from a
call signature. [Group, targets, scoped checks and ranking](erased-producers-20261014.csv).

WK's current leading uncompiled SC callees are the mmap-lock iterators,
reached by 188/186/185 BusyBox paths. M2's saved source graph separately gives
the group overlapping reach of 1,577 CORE / 14,851 image / 839 BusyBox roots;
these are dependencies, not marginal admission gains. No SC losses occur in
the completed WK scope. Its headline remains **783 compiled / 92 own / 77
closed of 1,012**; containing WK acceptance is pending.

Raw paired queries, frozen C++ sources and failures are compressed under
`results/sc-erased-producers-20261014/evidence.tar.gz`. No KVM or image round.

LF publication preserves 2,129 parsed records; the staged refusal and readback
are retained in `publication-check-repair.json.gz` under the same raw directory.
