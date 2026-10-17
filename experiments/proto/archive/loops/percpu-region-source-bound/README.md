# Allocator metadata scan: capacity and signed starting index

**Question.** Can bounds on the metadata-array capacity and initial bit
offset admit the original `pcpu_next_md_free_region` loop, without splitting
it or changing verifier limits?

**Setup.** One actual Linux leaf from WK's prepared `163930Z` module.
Compare unrestricted values, a capacity-only bound of 512 blocks, and both
capacity and initial-offset bounds at 8, 32, 128 and 512 blocks. The C++ LLVM
transform retains the source loop and every output store. Separate native
and eBPF KVM guests test 528 private metadata requests: empty/full blocks,
interior hints, suffixes, cross-block regions, equal hints, different starting
positions and zero-iteration exits. Native runs the original and an observation
clone; an independent free-bit model checks both output integers.

**Result.** Unrestricted and capacity-only forms stop at **8,193 jumps**,
after 278,500 and 151,594 processed instructions. Both bounds together admit
the original loop in all four capacities, independently checking `region_scan`:

| Maximum blocks | Processed instructions / states | Executed comparisons |
|---:|---:|---:|
| 8 | 1,452 / 87 | 216 |
| 32 | 6,552 / 265 | 320 |
| 128 | 27,096 / 985 | 424 |
| 512 | 109,272 / 3,865 | 528 |

Limits stay at 1,000,000 processed instructions. Each admitted form has
238 BPF slots; JIT sizes are 1,192/1,192/1,198/1,198 bytes. All **1,488
comparisons** preserve both outputs, every input byte outside those outputs,
**133,024 ordered reads and writes**, including 48,114 writes, zero errors.
Regions reach 524,288 bits. Completed re-entry and invalid-control tests pass.
The 48-byte diagnostic frame carries no loop state; no cuts or encoding work.

**What it teaches.** Array capacity alone does not establish a short scan
when the source's initial index comes from a signed shift. The caller's
nonnegative bounded offset supplies the missing fact in this private setup.
Here that is sufficient through 512 blocks; no loop split is needed.
Both output writes matter: the source resets `bits` even when the loop does
not execute, and a right-edge hint can precede the requested bit offset.

The bounds are **diagnostic producer facts**, not a recovered Linux-wide
maximum. Inserted unsigned minima bound `nr_pages` to the selected capacity
and the initial bit offset to capacity × 1,024. They leave every tested legal
value unchanged. Linux allocates the metadata array from the chunk's page
count, but no global maximum or all-writer inference is established here.
Private checked read/write adapters leave typed live objects, locks and the
complete producer contract open. Invalid inputs and output aliasing are not
assigned new source behavior. No runtime timing or WK gain is claimed.

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv), [native controls](native.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-percpu-region-source-bound-20261012-01/`
through `-04/`. The first controller fails a host indentation warning before
guests. Run two completes execution with compact verifier statistics. Run
three's basic logs retain only the final observer success; run four's full
logs retain the scan's named success. Both retries load identical objects on
the same image and execute no source entry.

LLVM 18.1.3/BPF v3; existing Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63 image, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
GCC 13.3.0/binutils 2.42. Each guest has four vCPUs and 1 GiB RAM.
This is not pristine upstream Linux or WK's current L1 image. No kernel
or verifier change. The [native-set stage](../../../../../docs/native-set.md) is
followed; its completed WK ranking remains pending at selection. No new
KOperation, registration, product edit or whole-image batch. Canonical IR,
BTF and image are read in place; only the selected derived unit is retained.

```sh
python3 experiments/proto/archive/loops/percpu-region-source-bound/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/percpu-region-source-bound/retry.py \
  --raw results/<fresh-run> --out results/<fresh-named-loads>
python3 experiments/proto/archive/loops/percpu-region-source-bound/extract.py \
  --raw results/<fresh-run> --retry results/<fresh-named-loads>
```

The published extract additionally uses `--prior ...-01 --short-log ...-03`.
If WK retires the prepared module, decompress the small retained `source.bc.gz`
and pass `--selected <derived-unit-path>`. Expanded work is removed after
compressed evidence is retained. Python orchestrates and reports; LLVM
transforms and libbpf control are C++.

Next distinct candidate: `pcpu_next_fit_region`'s allocation-size/alignment
relations and cross-block fallback, subject to WK's completed native-set ranking.

## Compiler shape for U

The [exact shared cut, state and resumption description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.
