# Returning steps for the last matching character

**Question.** Can the generic loop cut admit Linux's actual `strrchr` while
preserving its last-match pointer and complete byte-read sequence?

**Setup.** Extract the real Linux body and reuse the parser prototype's C++
loop cut. Separate native and stock-JIT KVM guests exercise 1,052 inputs:
early/repeated matches, misses, NUL searches, every byte value, embedded NULs
and integer arguments reduced to a character byte. Strings reach 8,191 bytes.

**Result.** Unsplit rejects for an infinite loop after 142 processed
instructions. Both returning forms admit under unchanged limits. All 2,104
completed comparisons retain the native pointer result and ordered byte
reads: 394,962 reads, zero errors. The record uses 112 bytes; its result cell
stays untouched through all 208,317 pending returns.

| Calls per entry | BPF slots / JIT bytes | Verifier work / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 93 / 493 | 111 / 8 | 196,429 |
| 16 | 156 / 778 | 174 / 16 | 11,888 |

**What it teaches.** A returning boundary must retain the cursor and earlier
candidate until the source finishes. The same generic cut carries both
without imposing a string length cap. Matching NUL returns the terminator
pointer; a miss returns NULL. Diagnostic nofault reads and encoded addresses
leave typed string lifetime, typed pointer results and compiled re-entry open.
No timing or whole-image admission gain is claimed.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native observations](native.csv), [attempt](attempts.csv).
Compressed raw: `results/proto-strrchr-verified-steps-20261012-01/`.

```sh
python3 experiments/proto/archive/loops/strrchr-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/strrchr-verified-steps/extract.py --raw results/<fresh-run>
```

The runner reads the prepared module, libbpf archive and existing image named
in `run.py`; it copies no canonical IR, BTF or image. C++ transforms LLVM and
controls libbpf; Python orchestrates guests and extracts reports. No product
edit or whole-image batch runs.
