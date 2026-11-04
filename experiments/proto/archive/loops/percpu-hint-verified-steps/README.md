# Allocator hint scans as separately verified steps

**Question.** Can the generic loop cut admit Linux's
`pcpu_chunk_refresh_hint`, retaining its real helper bodies and every
metadata update, without imposing a scan bound?

**Setup.** Extract the root and its two real helpers from WK's prepared
LLVM module. LLVM inlines the helpers and promotes their temporary integers;
the reused C++ cut splits all three resulting loops. Separate native and
stock-JIT KVM guests compare 480 private allocator layouts: full scans,
empty or promoted scan hints, alignment ties and regions spanning up to
512 metadata blocks. Native runs the original closure and a copy that
records accesses; an independent free-bit model checks the largest region.

**Result.** Unsplit rejects for an infinite loop after 300 processed
instructions. Both returning forms admit with the 1,000,000-instruction limit
unchanged. All 960 JIT completions preserve the native metadata and 758,174
ordered accesses, zero errors. The record uses 720 bytes.

| Calls per entry | BPF slots / JIT bytes | Verifier work / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 934 / 4,691 | 57,046 / 5,402 | 49,171 |
| 16 | 997 / 4,976 | 57,109 / 5,410 | 2,872 |

**What it teaches.** The same cut handles loops exposed by inlining real
helpers and preserves both hint promotion and cross-block aggregation.
Every pending return follows source writes: resumption must retain those
updates and the scan position. The conservative record is larger than a BPF
stack, but remains checked map memory. Private diagnostic read/write adapters
leave live allocator locks, typed objects, caller write authority and compiled
same-CPU re-entry open. No timing or whole-image gain is claimed.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native observations](native.csv), [layout](layout.csv), [attempts](attempts.csv),
[earlier load failures](failed-admission.csv).
Compressed raw: `results/proto-percpu-hint-verified-steps-20261012-01/`
through `-04/`. Attempts two and three run separate native guests; the final
BPF-only repair reuses attempt three's unchanged native code and observations.

```sh
python3 experiments/proto/archive/loops/percpu-hint-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/percpu-hint-verified-steps/extract.py \
  --raw results/proto-percpu-hint-verified-steps-20261012-04 \
  --failed-build results/proto-percpu-hint-verified-steps-20261012-01 \
  --failed-load results/proto-percpu-hint-verified-steps-20261012-02 \
  --failed-writer results/proto-percpu-hint-verified-steps-20261012-03
```

C++ transforms LLVM and controls libbpf; Python orchestrates guests and
extracts reports. No product code or whole-image batch changes. The runner
reads the canonical prepared module, libbpf archive and KVM image in place.

## Exact compiler shape for U

Inline the two actual `pcpu_next_md_free_region` calls and the actual
`pcpu_block_update`, then promote the helper output locals. The latter helper
has no loop. Three loops remain: the initial metadata scan, the enclosing
free-region loop, and the metadata scan in that loop's next-region call.
Cut only each taken natural-loop backedge, with a separate resume destination
for each helper invocation.

In either metadata scan, the source edge is `pcpu_next_md_free_region` block
`47` → `15`: aggregation or right-free selection has already updated `bits`
and possibly `bit_off`; the metadata pointer/index has advanced, and the
source has checked the new index against `nr_pages`. Save the new block
pointer, index, block offset and accumulated free-region length before
returning. Resume that scan's header, retaining its caller's continuation.
Do not rerun the helper's initialization that clears `bits`.

The enclosing cut follows `pcpu_block_update`'s metadata writes, advancement
of `bit_off` by `bits + 1`, and completion of the next-region helper. It
redirects the taken edge to the original outer `.preheader`, whose next body
updates the newly selected free region. Do not rerun hint promotion or clear
`contig_hint`/`scan_hint` on resumption. Both inlined helper exits and the
exhausted-chunk exit keep their normal source behavior.

The unchanged record has 90 full-width cells/720 bytes: six reserved cells
(full-scan argument in 2, phase in 4, result in 5) and 84 demoted cross-block
integers/pointers. These retain each scan's block cursor, offsets, accumulated
length, chunk/metadata field addresses and branch/join values. Actual chunk
metadata remains in the private input object; its stores occur before the
pending return rather than being deferred into the record. Phase 0 captures,
three distinct phases resume their own headers, and phase 4 is complete.
Taken edges return 0 after incoming PHI stores and phase selection; completion
returns 1; invalid/NULL returns 2. The
[shared demotion rule](../../../../../archive/experiments/proto/archive/loops/integer-parser-verified-steps/README.md#exact-compiler-shape-for-u)
and sixteen-call grouping are unchanged, with no source scan cap. Source
labels here describe unwrapped canonical bodies; inlining renames copies.
