# Caller-local output across a suspended callee return

Question: can a real caller keep its local output object while its parser
callee suspends, then execute its original load in a later entry?

Setup: use original Linux `_kstrtoull`, radix fixup, parser wrapper and
`_parse_integer_limit`. C++ puts the caller's four-byte radix and eight-byte
value into its saved record and rebuilds their addresses from that record.
A cut after the callee returns separates its store from the caller's load.
Compare one/sixteen steps per entry against native Linux in a separate KVM
guest. A negative control reinitializes the value word on the returned phase.

Result: all four forms admit with unchanged limits. All 250 correct comparisons
preserve source results, external output and ordered reads, stores, calls and
104 original local loads. Reinitialization produces 84 expected wrong outputs
and loads while preserving all numeric returns and reads. Zero unexpected
errors. Records use 128 caller plus 272 child bytes; correct verifier work is
649/703 instructions under the unchanged 1,000,000 limit.

What it teaches: a local object remains live after its callee returns and until
its caller's last use. Its value and address must survive the return-to-resume
edge. Safe storage and a correct return value do not establish that preservation.

[Analysis](analysis.md), [measurements](measurements.csv), [execution](execution.csv),
[local loads](local-loads.csv), [returned handoffs](handoffs.csv), [stores](stores.csv)
and [attempts](attempts.csv). Compressed raw: five attempts under
`results/proto-continuation-caller-local-output-20261012-{01,02,03,04,05}/`.

```sh
python3 experiments/proto/archive/loops/continuation-caller-local-output/run.py --out results/proto-local-repeat
python3 experiments/proto/archive/loops/continuation-caller-local-output/extract.py --raw results/proto-local-repeat --attempts-prefix results/proto-continuation-caller-local-output-20261012
```

Next compiler question: relocate the caller and child records together while
preserving the callee's live destination within the caller-local object.
