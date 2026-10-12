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
python3 experiments/proto/percpu-hint-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/percpu-hint-verified-steps/extract.py \
  --raw results/proto-percpu-hint-verified-steps-20261012-04 \
  --failed-build results/proto-percpu-hint-verified-steps-20261012-01 \
  --failed-load results/proto-percpu-hint-verified-steps-20261012-02 \
  --failed-writer results/proto-percpu-hint-verified-steps-20261012-03
```

C++ transforms LLVM and controls libbpf; Python orchestrates guests and
extracts reports. No product code or whole-image batch changes. The runner
reads the canonical prepared module, libbpf archive and KVM image in place.

## Compiler shape for U

The [exact shared cut, state and resumption description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.
