# Returning steps for length-limited case comparison

**Question.** Can the generic loop cut admit Linux's actual `strncasecmp`
while preserving its source length limit, complete integer result and
ordered string/classification-table reads?

**Setup.** Extract the function and its real `_ctype` initializer from WK's
prepared IR. Reuse the parser prototype's C++ loop cut. Separate native and
stock-JIT KVM guests exercise 2,319 inputs, including every byte value,
Latin-1 case pairs, length boundaries and embedded terminators.

**Result.** Unsplit rejects: `The sequence of 8193 jumps is too complex.`
Both returning forms admit independently under unchanged limits. All 4,638
completed comparisons match the original Linux result and full ordered read
streams: 487,900 string reads and 418,432 table reads, zero errors.
The continuation record uses 200 bytes.

| Calls per entry | BPF slots / JIT bytes | Verifier work / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 197 / 1,068 | 365 / 22 | 120,195 |
| 16 | 260 / 1,353 | 428 / 30 | 7,360 |

**What it teaches.** A source length bound alone does not prevent this
branching comparison from exceeding the verifier's jump-history limit.
Returning at the actual loop boundary admits it without changing that bound,
case folding or early exits. String reads still use a diagnostic nofault
helper; typed string lifetime and compiled re-entry remain open. No timing
or whole-image admission gain is claimed.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native observations](native.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-strncasecmp-verified-steps-20261012-01/`.

```sh
python3 experiments/proto/archive/loops/strncasecmp-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/strncasecmp-verified-steps/extract.py --raw results/<fresh-run>
```

The runner reads the prepared module and existing image named in `run.py`.
It copies no canonical IR, BTF or image. C++ transforms LLVM and controls
libbpf; Python orchestrates guests and extracts reports. No product edit or
whole-image batch runs.
