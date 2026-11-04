# Cutting the actual compiled XArray marked walk

Question: can a basic-block loop cut admit the saved `xas_find_marked`
under stock limits while preserving its traversal and cursor writes?

Setup: a C++ LLVM pass cuts the saved function's one backedge, carries SSA
values in a continuation record, and emits ordinary separately verified
functions. Six KVM guests provide native comparisons and six stock loads.
Eight private XArray layouts cross three marks, ten starts, three maxima,
restarted/positioned cursors and call groups of 1, 4 and 16.

Result: the original rejects with `infinite loop detected` after 130
processed instructions. The step and its groups admit after 729/748/808.
All 4,320 final native cases match result, full cursor, and source read/write
observations. The step has 487 BPF slots, zero BPF stack and a 448-byte
continuation beside its 56-byte cursor. Restarting at each pending return
changes 115 cases. Scalar spills of cursor-field addresses reject; deriving
those constant addresses from the checked cursor argument admits.

What it teaches: the actual compiler cut can remove this loop rejection,
but must retain source locals and pointer bounds as well as cursor bytes.
This tests private unchanged trees and synthetic bounded cursor storage.
It establishes neither arbitrary typed-node lifetime/write authority nor
BPF execution, concurrent traversal or a WK admission gain.

[Analysis](analysis.md), [admission](admission.csv), [cases](cases.csv),
[summary](summary.csv), [function costs](functions.csv), [state](state.csv),
[attempts](attempts.csv), [guests](guests.csv).
Lessons: [cursor state](../../../../../archive/lessons/xarray-advance-state-crosses-loop-cuts.md)
and [scalar pointer spills](../../../../../archive/lessons/loaded-pointer-is-scalar.md).
Raw: `results/proto-xarray-compiled-steps-20261011/`, compressed and retained.

```sh
python3 experiments/proto/archive/loops/xarray-compiled-steps/run.py --out results/proto-xarray-compiled-steps-new
python3 experiments/proto/archive/loops/xarray-compiled-steps/extract.py --raw results/proto-xarray-compiled-steps-new --out /tmp/xarray-step-report
```

The runner reads the retained selected LLVM unit and historical driver named
in `run.py`; existing prototype loaders and KVM transport are reused.
`final_load.py` records the publication's additional single-object load.
No product change, whole-image batch or timing study.
