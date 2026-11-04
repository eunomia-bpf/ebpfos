# A bounded entry loop with a ceiling read from a scalar field

**Question.** Can a range-checked scalar field control the entry loop instead
of a compile-time ceiling, while retaining admission and completed Linux calls?

**Setup.** Two objects: constant 128 and dynamic 1–128. The C++ LLVM pass loads
the full 64-bit field once, checks its range before truncating to 32 bits,
then uses that value in the loop comparison. Each iteration calls the same
independently verified global helper, which steps `strpbrk` and moves its
pending 80-byte record. One dynamic object runs at 1/8/32/127/128 in fresh
loaded instances. Separate native Linux and stock-verifier/JIT KVM guests
compare 1,961 inputs per instance. Only this named leaf is extracted.

**Result.** Both objects admit with unchanged limits and independent named
checks for handoff, step, reader and copy.

| Object | Processed instructions | BPF slots | JIT bytes |
|---|---:|---:|---:|
| Constant 128 | 2,329 | 282 | 1,431 |
| Dynamic 1–128 | 2,592 | 290 | 1,473 |

All **11,766 comparisons** preserve Linux pointer results, both arrays and
**2,781,420 ordered reads**, zero errors. Each instance completes the same
458,425 handoffs, including the longest 261,631-handoff source call.
At ceiling 128 the dynamic and constant forms have identical per-input entry
counts and results. All 150 invalid-ceiling controls return before changing
any byte of source/diagnostic storage or either record. These are entry
configuration controls, not invalid Linux source inputs.

Helper text remains byte-identical. The dynamic entry grows 176→240 bytes;
verification work is the same at all five selected values. An initial
controller indentation warning stopped the build before any guest ran; the
braced retry passes and both attempts are retained.

**What it teaches.** This loop needs a checked upper bound, not a constant
trip count. One admitted object supports different batch sizes while keeping
source progress separate. Checking the original width also refuses high-bit
values whose low bits look valid. The finite execution checks and entry counts
measure no cycle benefit or general source-pointer lifetime guarantee.

[Analysis](analysis.md), [measurements](measurements.csv), [execution](execution.csv),
[constant control](constant-128-cases.csv), [dynamic one](dynamic-1-cases.csv),
[eight](dynamic-8-cases.csv), [32](dynamic-32-cases.csv),
[127](dynamic-127-cases.csv), [128](dynamic-128-cases.csv),
[guards](guards.csv), [Linux controls](native.csv), [interfaces](functions.csv),
[BTF fields](btf-fields.csv), [code comparison](code-comparison.csv),
[layout](diagnostic-layout.csv), [allocations](allocations.csv), [attempts](attempts.csv).

Compressed raw: `results/proto-continuation-runtime-ceiling-20261012-01/`
(failed host build) and `results/proto-continuation-runtime-ceiling-20261012-02/`
(completed guests).

```sh
python3 experiments/proto/archive/loops/continuation-runtime-ceiling/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/continuation-runtime-ceiling/extract.py \
  --raw results/proto-continuation-runtime-ceiling-20261012-02 \
  --failed results/proto-continuation-runtime-ceiling-20261012-01
```

Next compiler question: can the entry ceiling change between pending resumes
without making saved source progress depend on the batching schedule?
