# Nested parser calls preserve two local output objects

Question: can separately verified steps retain both real caller-local output
objects and execute the outer caller's original width and range check?

Setup: extract only original Linux `kstrtouint`, `kstrtoull`, `_kstrtoull` and
the integer parser helpers. Keep `kstrtouint`, `_kstrtoull` and the parser loop
as three separately verified functions. Lift their fixed scalar locals into
saved records, retaining original initialization, loads, stores and checks.
Run one or sixteen steps per entry against original Linux code executed in a
separate KVM guest. A negative compiler control narrows the outer 64-bit
local to 32 bits before the original range check.

Result: all four forms admit with unchanged limits. All 88 correct comparisons
preserve native results, four-byte outputs and ordered source effects. Early
narrowing changes 34 `-ERANGE` results into success and writes 34 wrong outputs.
Both forms still retain identical input reads, call arguments and original
64-bit stores. The records use 104 + 128 + 272 = 504 bytes. Correct verifier
work is 836/921 processed instructions. All 6,432 entry checks, including
528 completed re-entries, pass with zero unexpected errors.

What it teaches: the outer destination's width does not determine the width
of a live temporary. The compiler must retain the complete value until the
source range check executes. Bounds and separate verification do not detect
premature narrowing that preserves the low word.

[Analysis](analysis.md), [measurements](measurements.csv), [execution](execution.csv),
[cases](cases.csv), [stores](stores.csv), [local loads](local-loads.csv),
[selected entries](selected-entries.csv) and [attempt](attempts.csv). Raw:
`results/proto-continuation-nested-local-output-20261012-01/` (compressed).

```sh
python3 experiments/proto/archive/loops/continuation-nested-local-output/run.py --out results/proto-nested-repeat
python3 experiments/proto/archive/loops/continuation-nested-local-output/extract.py --raw results/proto-nested-repeat
```

Next compiler question: share one child record between mutually exclusive
source call sites while preserving `kstrtoll`'s sign and range checks.
