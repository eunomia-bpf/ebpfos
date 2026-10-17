# Returning steps for NUL-terminated case comparison

**Question.** Can the generic loop cut admit Linux's actual `strcasecmp`
without a length cap, retaining the full integer result and unconditional
string/classification-table read order through the terminating iteration?

**Setup.** Select the function and real `_ctype` initializer from durable
canonical Linux IR. Reuse the parser prototype's C++ loop cut. Separate
native and stock-JIT KVM guests exercise 1,910 cases: every byte value,
Latin-1 case pairs, early mismatches, embedded NULs and long equal strings.
This differs from the earlier bounded comparison: `strcasecmp` folds both
bytes before testing either exit and reads the table for NUL too.

**Result.** Unsplit rejects for an infinite loop after 188 processed
instructions. Both returning forms admit with the 1,000,000-instruction limit
unchanged. All 3,820 JIT completions preserve the original Linux result and
865,864 ordered reads, zero errors. The continuation record uses 128 bytes.

| Calls per entry | BPF slots / JIT bytes | Verifier work / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 155 / 802 | 268 / 18 | 106,323 |
| 16 | 218 / 1,087 | 331 / 26 | 6,432 |

**What it teaches.** Returning at the source backedge preserves the complete
folding iteration, including both table reads at termination. Empty versus
`"A"` returns -97; results span -255 to 255. The result cell remains untouched
through all 112,755 pending returns. Diagnostic nofault reads leave typed
string lifetime, fault behavior and compiled re-entry open. No timing or
whole-image gain is claimed.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native observations](native.csv), [classification bytes](classification.csv),
[attempts](attempts.csv).
Compressed raw: `results/proto-strcasecmp-verified-steps-20261012-01/` and
`-02/`. The first extraction finds WK's prepared module absent; the second
uses the durable canonical original, explicitly a different input.

```sh
python3 experiments/proto/archive/loops/strcasecmp-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/strcasecmp-verified-steps/extract.py \
  --raw results/proto-strcasecmp-verified-steps-20261012-02 \
  --missing-input results/proto-strcasecmp-verified-steps-20261012-01
```

C++ transforms LLVM and controls libbpf; Python orchestrates guests and
extracts reports. The runner reads canonical IR, libbpf and the existing
KVM image in place. No product edit or whole-image batch runs.
