# Returning steps for the zero-bit search

**Question.** Does the generic loop cut also admit Linux's actual
`_find_next_zero_bit`, preserving its result and word-read order without
restricting the source bit count?

**Setup.** Extract this function from WK's prepared Linux IR. Reuse the
existing assembly decoder and integer bit-scan lowering, then the parser
prototype's C++ loop cut. Separate native and stock-JIT KVM guests exercise
1,228 inputs. This follows the measured set-bit search; it tests the next
ranked body, including its complemented words and all-ones continuation.

**Result.** The unsplit form rejects for an infinite loop after 191 processed
instructions. Both returning forms admit; their primitive verifies independently.
All 2,456 completed comparisons match the original native result and ordered
word reads: 73,884 reads, zero errors. The continuation record uses 184 bytes.

| Calls per entry | BPF slots / JIT bytes | Verifier work / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 184 / 924 | 292 / 24 | 35,835 |
| 16 | 247 / 1,209 | 355 / 32 | 2,107 |

**What it teaches.** The same loop cut works on the zero-bit search without
a new bound or function-specific transformation. It retains partial-word
masking, skipping full words, and the final minimum with the source extent.
Typed bitmap lifetime and a compiled re-entry runtime remain open; reads use
a diagnostic nofault helper. No timing or whole-image admission gain is claimed.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native observations](native.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-bitmap-zero-verified-steps-20261012-01/`.

```sh
python3 experiments/proto/archive/loops/bitmap-zero-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/bitmap-zero-verified-steps/extract.py --raw results/<fresh-run>
```

The runner reads the prepared module, frozen compiler plugins and existing
image named in `run.py`. It extracts only this function and copies no canonical
IR, BTF or image. C++ transforms LLVM and controls libbpf; Python orchestrates
the guests and extracts reports. No whole-image batch or product edit runs.

## Exact compiler shape for U

The sole cut is the taken edge from source block `20` to `.preheader` in
`_find_next_zero_bit`: a later bitmap word has already been read and found
all ones. Save the incremented word index before returning; resumption at
`.preheader` increments it again and checks the source extent before reading
the next word. Do not reread the word just tested. The initial masked word
is read before this loop, and its start-bit mask is not reapplied on resumption.
The bit scan and final minimum with `nbits` stay on the normal success path.
The source exit returning `nbits` is not cut.

The unchanged 23-cell/184-byte record has bitmap address in cell 0, count in
2, start in 3, phase in 4 and result in 5 (cell 1 unused). Cells 6–22 hold
seventeen demoted cross-block values, including the bitmap base, source
extent, current/next word index, masked first-word value, selected word and exit/join
values. They are full-width redundant SSA cells, not a compact hand-written
state. Phase 0 captures arguments, 1 resumes `.preheader`, and 2 is complete.
A taken edge stores the header's incoming values and phase 1, then returns 0;
completion stores the source result and phase 2, then returns 1. Pending does
not publish a result. NULL/invalid phase returns 2. Sixteen ordinary finite
calls group steps without bounding the number of source words.

The [shared demotion and edge-store rule](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u)
applies unchanged. The named blocks describe the canonical source before
wrapping; clone labels can differ in the earlier prepared module. Private
read adapters leave live bitmap type and lifetime obligations open.
