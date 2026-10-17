# Folio PTE scan: source bound versus returning steps

**Question.** Is the source's one-page-table extent sufficient to admit
`folio_pte_batch` with unchanged verifier limits, or does this scan need
separately verified steps?

**Setup.** One actual Linux leaf from WK's prepared `163930Z` LLVM module.
Compare unrestricted code, a redundant page-table bound for valid callers,
and the unchanged generic backedge cut at one/sixteen calls per entry.
Separate native and eBPF KVM guests test 5,616 private folio/PTE requests.
Cases vary folio ends, table offsets, caller extents, ignored/retained bits,
PFN mismatches, high PFNs and PROT_NONE's inverted PFN representation.
Native runs the original and an observation clone; an independent PFN/flag
model checks the count. No whole-image batch.

**Result.** The full 512-entry bound is insufficient for this diagnostic
form: it reaches **1,000,001 processed instructions**. Unrestricted code
reaches **8,193 jumps** at 245,658 instructions. Compact retries of the same
objects confirm E2BIG; their earlier verbose logs returned ENOSPC instead.

| Accepted form | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---|---:|---:|---:|
| One step | 235 / 1,230 | 369 / 21 | 117,432 |
| Sixteen-call group | 298 / 1,515 | 424 / 28 | 6,552 |

Both verify independently with the 1,000,000-instruction limit unchanged.
All **11,232 comparisons** preserve the count, **273,096 ordered reads**
and every input byte, zero errors. Counts reach 512. Every pending trace
prefix matches native and leaves the result sentinel untouched. The record
is 208 bytes; no encoding refinement. Completed re-entry is idempotent,
and invalid control positions refuse without mutation.

**What it teaches.** A finite source extent does not guarantee cheap proof
work. This full-page form still exposes unrestricted PTE/folio values to the
verifier; stronger producer facts could change the result. Returning at the
backedge bounds each verification unit without truncating the scan. The
source's folio-end minimum, ignored-bit mask, mismatch exit and inverted-PFN
advance stay intact. Live typed objects, locking and compiled re-entry remain
open; nofault reads and the private `vmemmap_base` relation are diagnostic.

The bound uses the documented valid-caller contract: `max_nr` cannot cross
the current PTE page. Its inserted minimum leaves every tested valid request
unchanged. This does not establish that the compiler recovered that bound
from all real callers, or define behavior for an invalid extent.

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv), [native controls](native.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-folio-pte-source-bound-20261012-01/` through
`-03/`. First, the observer incorrectly passes a map address to a scalar
parameter, stopping all loads before loop checking. The repaired run executes
both accepted forms. The final guest retries only the negative objects with
compact logs; it executes no source code.

LLVM 18.1.3/BPF v3; existing Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63 image, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
GCC 13.3.0/binutils 2.42. Each guest has four vCPUs and 1 GiB RAM.
This is not pristine upstream Linux or WK's current L1 image. No timing claim.

The [native-set stage](../../../../../docs/native-set.md) is followed; completed
full-run WK results remain pending at selection. No new KOperation, native
registration, product change or WK gain. Canonical IR/BTF/image are read in
place. LLVM changes and libbpf control are C++; Python orchestrates/reports.

```sh
python3 experiments/proto/archive/loops/folio-pte-source-bound/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/folio-pte-source-bound/retry.py \
  --raw results/<fresh-run> --out results/<fresh-negative-retry>
python3 experiments/proto/archive/loops/folio-pte-source-bound/extract.py \
  --raw results/<fresh-run> --retry results/<fresh-negative-retry>
```

The publication extract also uses `--prior results/proto-folio-pte-source-bound-20261012-01`.
If WK retires the prepared module, decompress the small retained `source.bc.gz`
and pass `--selected <derived-unit-path>`. Expanded work is removed after
compressed evidence is retained.

Next distinct candidate: `pcpu_next_md_free_region`'s metadata-block extent
and signed index relations, subject to WK's completed native-set ranking.

## Compiler shape for U

The [exact shared cut, state and resumption description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.
