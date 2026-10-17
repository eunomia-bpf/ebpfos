# Reconstruct a signed callee result after suspension

**Question.** Can the compiler preserve a signed 32-bit callee result across
suspension and retain its original widening to 64 bits in the caller?

**Setup.** Extract only real Linux `bpf_strncmp` and `strncmp`. Reuse the C++
LLVM caller/callee cuts. Compare one and sixteen caller steps per entry,
with correct 32-bit reconstruction and a negative compiler control that
bypasses the caller's signed widening. Separate native and BPF KVM guests
run 2,579 inputs per form. The source returns only `-1`, `0` and `1`.

**Result.** All four forms independently verify, with unchanged limits.
All **5,158 correct-form comparisons** preserve the full native result,
**707,504 ordered reads**, **5,158 call-argument tuples** and both arrays.
Each form performs 174,301 child pending returns; the longest call has 255.

The negative forms preserve all reads and low 32-bit results but produce
**2,558 wrong full-width results**: `0x00000000ffffffff` replaces native
`0xffffffffffffffff`. Their remaining 2,600 nonnegative comparisons agree.
There are zero unexpected errors; the wrong results are retained controls.

| Compiler form | Caller steps per entry | Processed instructions | BPF slots | JIT bytes |
|---|---:|---:|---:|---:|
| Reconstruct 32 bits; preserve signed widening | 1 | 382 | 284 | 1,582 |
| Reconstruct 32 bits; preserve signed widening | 16 | 445 | 347 | 1,867 |
| Bypass signed widening | 1 | 380 | 282 | 1,574 |
| Bypass signed widening | 16 | 443 | 345 | 1,859 |

**What it teaches.** Saving a narrow result in a 64-bit word does not change
its source type. Restore that type before its caller's existing casts and
operations. A low-word check would accept every wrong result here. This
finite experiment leaves arbitrary signed values, typed string lifetime,
source faults and compiled re-entry open.

[Analysis](analysis.md), [measurements](measurements.csv), [execution](execution.csv),
[native controls](native.csv), [correct one](variant-101-cases.csv),
[correct sixteen](variant-116-cases.csv), [negative one](variant-201-cases.csv),
[negative sixteen](variant-216-cases.csv), [selected values](selected-cases.csv),
[layout](frame-layout.csv), [code comparison](code-comparison.csv),
[interfaces](functions.csv), [BTF fields](btf-fields.csv), [attempts](attempts.csv),
[initial reference failures](initial-reference-failures.csv).
Compressed raw: `results/proto-continuation-signed-result-20261012-01/`
(failed fixture reference; native guest only) and `results/proto-continuation-signed-result-20261012-02/`
(corrected reference and measured BPF comparisons).

```sh
python3 experiments/proto/archive/loops/continuation-signed-result/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/continuation-signed-result/extract.py \
  --raw results/proto-continuation-signed-result-20261012-02 \
  --failed results/proto-continuation-signed-result-20261012-01
```

Next compiler question: preserve a real callee's output-parameter store exactly
once across suspended caller/callee steps.
