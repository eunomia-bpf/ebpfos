# Input/output aliasing across suspended calls

Question: does splitting the real `_parse_integer` caller and
`_parse_integer_limit` callee into separately verified steps preserve an
output word that shares storage with the input string?

Setup: extract only those two original Linux functions. The C++ transformation
forwards the caller's bounded eight-byte output pointer through the child
steps. Run 260 inputs/layouts in separate native and BPF-JIT KVM guests, with
one or sixteen child steps per entry. Compare the entire input area, output,
ordered reads, store and call arguments. A negative compiler control redirects
the callee's output to a separate word.

Result: all four forms admit with the verifier's 1,000,000 instruction-work
limit unchanged. The correct forms match all 520 native comparisons, including
416 outputs within the input area. The negative forms preserve all numeric
returns and reads but fail 416 output and memory-image comparisons. There are
zero unexpected errors. Correct verifier work is 550/619 instructions; records
use 72 caller plus 272 child bytes.

What it teaches: keeping the result and the store value is insufficient.
The compiler must retain the destination object and its relationship to other
source pointers across a suspended call. Verifier admission establishes safe
accesses; the native comparison detects a safe write to the wrong object.

See [analysis](analysis.md), [measurements](measurements.csv),
[execution](execution.csv), [native layouts](native.csv) and
[store comparisons](stores.csv). Raw logs and full memory images remain under
`results/proto-continuation-input-output-alias-20261012-01/` and `-02/`.

Reproduce from the repository root with a fresh output directory:

```sh
python3 experiments/proto/archive/loops/continuation-input-output-alias/run.py --out results/proto-alias-repeat
python3 experiments/proto/archive/loops/continuation-input-output-alias/extract.py --raw results/proto-alias-repeat --failed results/proto-continuation-input-output-alias-20261012-01
```

Next compiler question: retain a caller-local output object while its real
callee suspends, then execute the caller's original load of that object.
