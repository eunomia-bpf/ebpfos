# Returning steps for combined hash membership

**Question.** Can the generic loop cut admit Linux's actual `hash_contains_ip`
while preserving both bucket walks, their short-circuit exits and Boolean result?

**Setup.** Extract the real body, whose lookup helpers are already inlined,
and reuse the parser prototype's C++ loop cut. Separate native and stock-JIT
KVM guests exercise 2,364 pairs of private filter/exclusion tables, including
NULL and empty tables, modified flags, aliases and 2,048-entry chains.

**Result.** Unsplit rejects for an infinite loop after 181 processed
instructions. Both returning forms admit under unchanged limits. All 4,728
completed comparisons retain the native Boolean result and ordered reads:
227,100 reads, zero errors. Both loop boundaries use one 144-byte record.

| Calls per entry | BPF slots / JIT bytes | Verifier work / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 231 / 1,133 | 287 / 26 | 46,929 |
| 16 | 294 / 1,418 | 406 / 33 | 2,687 |

**What it teaches.** Returning at both source backedges retains the combined
predicate: a filter miss skips the exclusion walk; an empty filter permits it;
an exclusion match rejects the address. A phase identifies which walk resumes.
No chain cap or count-derived limit is introduced. Source reads remain
diagnostic nofault reads; typed memory, RCU lifetime and compiled re-entry
remain open. No timing or whole-image admission gain is claimed.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native observations](native.csv), [attempt](attempts.csv).
Compressed raw: `results/proto-hash-contains-verified-steps-20261012-01/`.

```sh
python3 experiments/proto/archive/loops/hash-contains-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/hash-contains-verified-steps/extract.py --raw results/<fresh-run>
```

The runner reads the prepared module, libbpf archive and existing image named
in `run.py`; it copies no canonical IR, BTF or image. C++ transforms LLVM and
controls libbpf. C fixture code logs reads; Python orchestrates and extracts.
There is no product edit or whole-image batch.
