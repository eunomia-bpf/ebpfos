# Initialize child fields that can be read before assignment

Question: can the compiler remove whole-child-record clearing while retaining
source initialization and correct execution through repeated parser calls?

Setup: retain original Linux `kstrtoll`, `_kstrtoull` and parser-loop bodies as
separately verified steps, with the shared 536-byte record from the preceding
prototype. C++ LLVM definite-assignment analysis follows pending returns to
their resume blocks and uses child completion summaries. Compare full/required-
field initialization with one/sixteen steps per entry. Run 62 inputs forward
and backward on the same child storage against native Linux in a separate KVM
guest. Reset only the outer caller record between invocations.

Result: all four forms admit with unchanged limits. All 496 comparisons retain
native results and ordered source effects, including 492 invocations with
retained child data. Required clearing stores fall 84→2 per invocation;
five argument stores and original source initialization remain. Loaded code
loses 138 BPF instructions and 925 JIT bytes. Verifier work changes
921/1,019→819/917 processed instructions. All 20,428 entry checks and
1,488 completed re-entries pass with zero unexpected errors.

What it teaches: private saved fields need entry initialization only when a
legal source path can read them before assignment. Resume edges and successful
child returns are part of that analysis. Here only each child's phase needs
clearing; arguments are supplied, and source locals/SSA values are assigned
before use. This does not authorize removing source initialization stores.

[Analysis](analysis.md), [measurements](measurements.csv), [execution](execution.csv),
[initializers](initializers.csv), [field analysis](initialization-fields.csv),
[cases](cases.csv) and [attempts](attempts.csv). Compressed raw:
`results/proto-continuation-child-initialization-20261012-{01,02}/`.

```sh
python3 experiments/proto/archive/loops/continuation-child-initialization/run.py --out results/proto-init-repeat
python3 experiments/proto/archive/loops/continuation-child-initialization/extract.py --raw results/proto-init-repeat
```

Next compiler question: pack carried scalar values at their original widths
while preserving parser results and resumptions.
