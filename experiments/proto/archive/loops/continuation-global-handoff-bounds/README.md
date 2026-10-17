# Larger bounded loops around an independently verified handoff

**Question.** Can a global handoff helper remain admitted at entry ceilings
8, 32 and 128 while completing the same long Linux call and preserving its
read order?

**Setup.** A C++ LLVM pass cuts `strpbrk` at its loop backedges. One global,
zero-argument helper executes a step, copies its pending 80-byte record to the
other allocation, invalidates the old phase and selects the destination.
A bounded entry loop calls it up to 8/32/128 times, returning early on completion.
The diagnostic buffer sits after source storage. Separate native Linux and
stock-verifier/JIT KVM guests run 1,961 inputs per form. Only this named leaf
is extracted; source-byte observations use the stock probe-read helper.

**Result.** All three admit with unchanged limits and named independent checks
for the handoff, step, reader and copy.

| Entry ceiling | Processed instructions | BPF slots | JIT bytes | Outer entries* |
|---|---:|---:|---:|---:|
| 8 | 529 | 282 | 1,428 | 62,773 |
| 32 | 889 | 282 | 1,428 | 19,984 |
| 128 | 2,329 | 282 | 1,431 | 9,325 |

*Includes two completed/invalid re-entry controls per input.

All **5,883 comparisons** preserve Linux pointer results, both source arrays
and **1,390,710 ordered reads**, zero errors. Each form completes the same
458,425 handoffs, including the longest 261,631-handoff case. All executing
address and selector checks pass. The 1,936-byte helper text is identical;
the entry's only instruction difference is the ceiling immediate. Builds,
guests and extraction pass on the first attempt.

**What it teaches.** Larger bounded batches reduce returns to the controller
without duplicating the helper or capping this tested source call. Independent
verification keeps this experiment well below the unchanged work limit.
These are instruction-work and entry counts, not cycle measurements. Typed
source lifetime and a compiled runtime retaining CPU/context remain open.

[Analysis](analysis.md), [measurements](measurements.csv), [execution](execution.csv),
[eight](global-8-cases.csv), [32](global-32-cases.csv),
[128](global-128-cases.csv), [Linux controls](native.csv),
[function interfaces](functions.csv), [BTF fields](btf-fields.csv),
[code comparison](code-comparison.csv), [diagnostic layout](diagnostic-layout.csv),
[allocations](allocations.csv) and [attempt](attempts.csv).
Compressed raw: `results/proto-continuation-global-handoff-bounds-20261012-01/`.

```sh
python3 experiments/proto/archive/loops/continuation-global-handoff-bounds/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/continuation-global-handoff-bounds/extract.py \
  --raw results/proto-continuation-global-handoff-bounds-20261012-01
```

Next compiler question: can the entry loop take its ceiling from a range-checked
scalar field rather than a compile-time constant, while preserving admission
and the same completed Linux calls?
