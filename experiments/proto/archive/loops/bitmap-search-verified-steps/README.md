# Returning steps for the real bitmap search

**Question.** Can a generic loop cut admit `_find_next_bit` without a caller
bit-count cap, while preserving its complete result and word-read order?

**Setup.** Reuse the saved compiler-lowered Linux body and the parser
prototype's C++ backedge cut. One or sixteen finite calls run per entry.
Separate native and stock-JIT KVM guests test 1,228 inputs. The native guest
runs both the original source and an observation clone that records word
reads. No whole-image batch runs.

**Result.** Unsplit rejects for an infinite loop after 638 processed
instructions. The primitive and sixteen-call group verify independently.
All 2,456 completed comparisons match native results and read order: 73,880
word reads, zero errors. Inputs include 65,536-bit empty scans, partial final
words, every first/second-word bit, and full-width counts with mapped answers.

| Calls per entry | BPF slots / JIT bytes | Verifier work / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 183 / 889 | 288 / 24 | 35,835 |
| 16 | 246 / 1,174 | 351 / 32 | 2,107 |

**What it teaches.** A returning loop boundary handles this unrestricted
word search under unchanged verifier limits. Its simple continuation record
uses 168 bytes. Carrying an interior record pointer as an integer lost its
verifier type in an earlier attempt; the adapter instead keeps the verified
record argument available. Source bitmap reads remain diagnostic nofault
reads, so original typed pointer/lifetime and compiled-runtime admission
remain open. No cycle result or WK admission gain is claimed.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native observations](native.csv), [all attempts](attempts.csv).
Raw: `results/proto-bitmap-search-verified-steps-20261011-05/`; attempts `-01`
through `-04` retain construction failures, load refusals and the earlier
native observer attributes. All raw is compressed; canonical inputs/images
are read in place.

```sh
python3 experiments/proto/archive/loops/bitmap-search-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/bitmap-search-verified-steps/extract.py --raw results/<fresh-run>
```

The runner needs the prepared WK module, retained selected lowered unit and
existing image named in `run.py`. C++ transforms LLVM and controls libbpf;
Python only orchestrates and extracts.

## Compiler shape for U

The [exact shared cut, state and resumption description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.
