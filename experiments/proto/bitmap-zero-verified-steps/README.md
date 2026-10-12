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
python3 experiments/proto/bitmap-zero-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/bitmap-zero-verified-steps/extract.py --raw results/<fresh-run>
```

The runner reads the prepared module, frozen compiler plugins and existing
image named in `run.py`. It extracts only this function and copies no canonical
IR, BTF or image. C++ transforms LLVM and controls libbpf; Python orchestrates
the guests and extracts reports. No whole-image batch or product edit runs.

## Compiler shape for U

The [exact shared cut, state and resumption description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.
