# Interleaved calls retain separate local output objects

Question: can two suspended parser calls share compiled code while each
callee retains its own caller-local output object?

Setup: original Linux `_kstrtoull` and its real parser child use separate
400-byte saved records, inputs and outputs. Eight input pairs run sequentially,
alternating in either order, or in two-entry bursts. Compare one/sixteen steps
per entry with native Linux in a separate KVM guest. A negative compiler
control makes both children write to the first caller's local word.

Result: all forms admit with unchanged limits. All 128 correct call comparisons
preserve native results, outputs and ordered effects. The shared destination
causes 64 wrong outputs: 40 in the second call and 24 in the first. Its 64
wrong destinations cause 58 visible changes to the other call; pointer equality
also detects six writes of an already-present value. All 25,000 entries and
other-call checks pass, including expected negative effects; zero unexpected
errors. Correct verifier work is 737/773 instructions.

What it teaches: a local value remains live between its callee's final store
and its caller's load. A separately saved loop state cannot protect that value
if another call receives its address. Safe bounds do not establish the correct
object instance, and schedule order can hide the resulting overwrite.

[Analysis](analysis.md), [measurements](measurements.csv), [execution](execution.csv),
[stores](stores.csv), [selected entries](selected-entries.csv),
[local loads](local-loads.csv) and [attempt](attempts.csv). Compressed raw:
`results/proto-continuation-interleaved-local-output-20261012-01/`.

```sh
python3 experiments/proto/archive/loops/continuation-interleaved-local-output/run.py --out results/proto-interleaved-repeat
python3 experiments/proto/archive/loops/continuation-interleaved-local-output/extract.py --raw results/proto-interleaved-repeat
```

Next compiler question: preserve two caller-local output objects through
nested real parser calls, including the outer caller's width/range check.
