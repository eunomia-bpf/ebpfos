# Mutually exclusive parser calls share one child record

Question: can the compiler share saved child storage between Linux's two
`kstrtoll` call sites while retaining the original sign and range checks?

Setup: original `kstrtoll` branches both call `_kstrtoull`, whose real parser
loop remains separately verified. A C++ LLVM reachability check permits
storage sharing only when neither call can reach the other and both call the
same function. Compare separate/shared records with one/sixteen steps per
entry against native Linux code executed in a separate KVM guest. Verify the
actual emitted call sites and the unused separate record.

Result: all four forms admit with unchanged limits. All 248 comparisons retain
native return values, complete eight-byte outputs and ordered source effects,
including `LLONG_MIN` and overflow. The shared form reduces saved storage
936→536 bytes, removes one BPF instruction and seven JIT bytes, and retains
both emitted calls. Verifier work changes 922/1,011→921/1,019 processed
instructions. All 10,214 entry checks pass, including 5,107 full unused-record
checks and 744 completed re-entries; zero unexpected errors.

What it teaches: mutually exclusive call sites can share a private child
record without merging their code or caller checks. The compiler must establish
that their executions cannot overlap. Storage savings do not imply less
verifier work or faster execution.

[Analysis](analysis.md), [measurements](measurements.csv), [execution](execution.csv),
[cases](cases.csv), [call sites](call-sites.csv), [exclusive pairs](exclusive-pairs.csv),
[frame layout](frame-layout.csv) and [attempt](attempts.csv). Compressed raw:
`results/proto-continuation-exclusive-child-record-20261012-01/`.

```sh
python3 experiments/proto/archive/loops/continuation-exclusive-child-record/run.py --out results/proto-exclusive-repeat
python3 experiments/proto/archive/loops/continuation-exclusive-child-record/extract.py --raw results/proto-exclusive-repeat
```

Next compiler question: remove redundant whole-child-record clearing using
read-before-write analysis while preserving source initialization and repeated use.
