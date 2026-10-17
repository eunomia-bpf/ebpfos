# Moving caller-local output while the callee is suspended

Question: can the caller and child records move together while the callee
retains its destination inside the caller's local object?

Setup: retain original Linux `_kstrtoull` and `_parse_integer_limit`, with
ordinary inlining of radix fixup and the parser wrapper. Compare fixed records,
a move during the child loop and a move after the child returns. C++ copies the
400-byte record between two 512-byte slots, invalidates the old phase and marks
its local word. One/sixteen-step forms run against native Linux in a separate
KVM guest. A negative compiler control keeps the child destination in slot zero.

Result: all four forms admit with unchanged limits. All 750 correct comparisons
preserve native results, outputs and ordered effects. The negative control
writes into the retired local object 132 times, producing 54 wrong outputs and
loads despite matching all returns and input reads. All 554 moves use an
observed address change of 512 bytes. All 35,142 address checks and 35,142
retired-record checks pass, including the expected negative writes; zero
unexpected errors. Correct verifier work is 661/753 instructions.

What it teaches: copying values does not redirect a live destination. Derive
local addresses from the current checked call record. Moving after the callee
has finished cannot expose a destination that stayed in the old record.

[Analysis](analysis.md), [measurements](measurements.csv), [execution](execution.csv),
[moves](moves.csv), [stores](stores.csv), [local loads](local-loads.csv) and
[attempts](attempts.csv). Four compressed raw attempts remain under
`results/proto-continuation-local-output-relocation-20261012-{01,02,03,04}/`.

```sh
python3 experiments/proto/archive/loops/continuation-local-output-relocation/run.py --out results/proto-local-move-repeat
python3 experiments/proto/archive/loops/continuation-local-output-relocation/extract.py --raw results/proto-local-move-repeat --failed results/proto-continuation-local-output-relocation-20261012-01
```

Next compiler question: interleave two suspended parser calls while each
callee retains its own caller-local output object.
