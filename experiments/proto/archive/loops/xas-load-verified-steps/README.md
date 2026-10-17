# Returning steps for the real XArray load

**Question.** Can a generic LLVM backedge cut admit and execute `xas_load`,
preserving its complete result and cursor reads/writes under unchanged stock
limits?

**Setup.** Extract the actual root and `xas_start` from prepared WK IR; inline
the real helper and reuse the parser's C++ loop cut. The 56-byte cursor follows
the spill fields and keeps direct accesses through the typed record argument.
Separate native and stock-JIT KVM guests test 1,278 fixed private inputs.
The selected source build has ordinary descent without multi-index sibling
handling; the earlier marked-walk experiment tests a different function.

**Result.** Unsplit rejects for an infinite loop after 159 processed
instructions. Primitive and sixteen-call group verify independently. All
2,556 compiled comparisons match the original native result, all 56 cursor
bytes and 38,566 ordered source events, with unchanged input tables and zero
errors. The record uses 248 bytes, including the cursor.

| Calls per entry | BPF slots / JIT bytes | Verifier work / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 300 / 1,618 | 439 / 34 | 1,780 |
| 16 | 363 / 1,903 | 497 / 40 | 0 |

**What it teaches.** Source cursor writes are part of the walk; retaining only
its current node cannot replace the source loop's control position and live
values. A cut can preserve the exact cursor access schedule. Constant cursor
field addresses must be reconstructed from the checked record rather than
carried as integer addresses. Internal retry/zero entries, encoded values,
NULL results and cursor error/bounds states remain distinct. Diagnostic
nofault tree reads leave original typed-node lifetime, RCU context and compiled
re-entry open; no multi-index, timing, WK gain or boot result is claimed.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native controls](native.csv), [all attempts](attempts.csv).
Raw: `results/proto-xas-load-verified-steps-20261012-02/`; `-01/` retains the
initial C++ build error and runs no object or guest. All raw is compressed.
Canonical IR/BTF and images are read in place; no whole-image batch runs.

```sh
python3 experiments/proto/archive/loops/xas-load-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/xas-load-verified-steps/extract.py --raw results/<fresh-run>
```

The prepared module, existing image and libbpf paths are in `run.py`. C++
transforms LLVM and uses libbpf; C logs diagnostic events. Python orchestrates
guests and extracts data.

## Compiler shape for U

The [exact shared cut, state and resumption description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.
