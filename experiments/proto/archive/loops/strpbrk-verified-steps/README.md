# First-match pointers across nested returning steps

**Question.** Can the generic loop cut admit `strpbrk`, preserving its first
matching input pointer or NULL and its cached accepted byte across both scans?

**Setup.** Extract one canonical Linux leaf, whose `strchr` scan is already
inlined. Reuse the parser prototype's C++ backedge cut. A native KVM guest
runs the original and a byte-read observation clone. A separate stock-JIT
guest runs the cut forms on the same 1,961 strings. Cases cover empty strings,
different accepted-byte orders, all byte values, embedded NULs and lengths
through 8,191 bytes. This adds actual BPF execution and pointer-return checks
to the earlier `strcspn` scan measurements. No whole-image run.

**Result.** Uncut rejects: `The sequence of 8193 jumps is too complex.` Both
returning forms admit under unchanged verifier limits. All 3,922 comparisons
preserve the native result pointer relative to each input allocation, both
input arrays and 927,140 ordered byte reads, zero errors. Seventeen
conservative spills plus six adapter slots occupy 184 bytes. The result
sentinel survives 486,761 pending returns combined.

| Calls per entry | BPF slots | JIT bytes | Processed instructions | Pending returns |
|---:|---:|---:|---:|---:|
| 1 | 180 | 978 | 266 | 458,425 |
| 16 | 243 | 1,263 | 344 | 28,336 |

Step and byte reader verify independently; so does the sixteen-call group.
The processed-instruction limit remains 1,000,000. A constructor count error
and an earlier controller timeout are retained. Increasing the diagnostic
timeout leaves emitted program sections and source loops unchanged.

**What it teaches.** An inner scan can finish while the outer input pointer
is still the return value. Keep that pointer, the cached outer byte and the
first accepted byte; reset only the inner cursor between input bytes. For
`ba` / `ab`, return input byte zero, even though it matches accepted byte one.
NULL is a completed source result, distinct from pending. One valid no-match
case needs 261,631 pending single steps, exceeding the first test timeout.
Typed pointer authority, lifetime, fault behavior and compiled re-entry remain
open; this is finite fixture evidence.

See [analysis](analysis.md), [measurements](measurements.csv),
[comparisons](cases.csv), [native controls](native.csv),
[examples](selected-cases.csv) and [attempts](attempts.csv).
Compressed raw: `results/proto-strpbrk-verified-steps-20261012-01/` through
`-03/`.

```sh
python3 experiments/proto/archive/loops/strpbrk-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/strpbrk-verified-steps/extract.py \
  --raw results/proto-strpbrk-verified-steps-20261012-03 \
  --attempt results/proto-strpbrk-verified-steps-20261012-01 \
  --attempt results/proto-strpbrk-verified-steps-20261012-02
```
