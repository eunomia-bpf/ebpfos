# Retaining an XArray marked walk across loop steps

Question: which state must a bounded step retain in `xas_find_marked`, and
does the tree's height or current index bound its original loop visits?

Setup: one native Linux KVM guest, six private XArray shapes, two marks,
ten starting indices, two maxima, restarted/positioned cursors and quanta
of 1, 4 and 16 phases. An instrumented source walk and separate bounded
function run under the same uninterrupted RCU scope; Linux's exported
function supplies the independent result and final-cursor control. A
negative control resets `advance` at each step entry. No BPF executes.

Result: all 1,440 cases match Linux's result, full final cursor and the
instrumented traversal-event arrays. The bounded walks make 1,647 pending
returns, at most 20 calls for one search. Resetting `advance` changes 320
results/cursors. Twenty-four cases rewind a sibling index; 96 take more
loop visits than tree levels. Those counts include three quantum variants
of each query: eight distinct rewinding queries and 32 exceeding height.

What it teaches: retain `advance`, initialization/completion phase, cursor,
maximum and mark. Descent/ascent can keep the index unchanged, and multi-index
entries can move it backward. A tree-height cap or an index-only ranking
relation does not describe this loop. Pending must remain distinct from a
completed NULL, including a free slot with a valid cursor. U and the compiler
workstreams own typed-node lifetime and admission; this measures the native gap.

[Analysis](analysis.md), [cases](cases.csv), [matrix](matrix.csv),
[summary](summary.csv), [guest](guest.csv),
[lesson](../../../../../archive/lessons/xarray-advance-state-crosses-loop-cuts.md).
Raw: `results/proto-xarray-marked-steps-20261011/`, compressed and retained.
No product change, whole-image batch or timing study.

```sh
python3 experiments/proto/archive/native-abi/xarray-marked-steps/run.py --out results/proto-xarray-marked-steps-new
python3 experiments/proto/archive/native-abi/xarray-marked-steps/extract.py --raw results/proto-xarray-marked-steps-new
```

The runner uses the retained native image and archived headers named in
`run.py`. The extractor writes adjacent CSVs.
