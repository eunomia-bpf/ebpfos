# Remembering skipped allocation intervals across verified steps

## Question

Can the unchanged generic loop cut compile `pcpu_find_zero_area` into
separately verified steps while preserving its largest skipped interval,
equal-size alignment tie, output writes and eventual allocation result?
The preceding populated-page prototype listed this question; its read-only
caller did not measure these writes. WK's completed native-set ranking was
still pending at selection. This is one selected compiler question.

## Setup

The unmodified function is in Linux `mm/percpu.c:1161`. It searches the
allocation bitmap, aligns a candidate, and searches that candidate for an
occupied bit. A failed candidate may update `largest_off` and `largest_bits`
before the next retry. Success returns its index; exhaustion returns the
candidate end beyond `size`. The remembered interval excludes free bits lost
to alignment, as the source comment specifies.

WK's linked IR has inlined this static function away. [source.c](source.c)
includes the original translation unit and retains the function's address;
Clang 18.1.3 compiles it with the existing configured kernel headers. The
configured preprocessed input is frozen compressed. The two real bitmap
helper bodies are extracted from WK's `20261012T163930Z/prepared/linked.bc`
in place. LLVM inlines both helpers: three loops, no private local to promote.
The seven source arguments remain intact in the native original.

[shape.cpp](shape.cpp) reuses the unchanged
[generic cut](../integer-parser-verified-steps/shape.cpp) at the allocation
retry and both bitmap word backedges. It also emits the unsplit control and
a group of sixteen ordinary step calls. It preserves existing full-width
storage without refining its encoding. The saved WK assembly/cttz plugins
reuse already landed TZCNT rules; no new KOperation is built or registered.

Separate four-vCPU, 1-GiB KVM guests run the original native Linux function
and the eBPF JIT. Checked private read/write adapters expose the actual source
accesses; writes are restricted to the two eight-byte outputs. Every pending
entry must match the native trace prefix and the corresponding source bytes.
Completed and invalid entries must leave the entire diagnostic record alone.
An independent bit-by-bit model checks the original return and ordered output
updates. [control.cpp](control.cpp) contains these comparisons.

The 3,035 requests cover sizes 0, 1, 63, 64, 65, 257, 1,024 and selected
65,536-bit scans, nine bitmap patterns, four request/alignment pairs, two
starting positions, six initial remembered intervals and three end-position
controls. Padding bits are occupied. These are private scalar/array fixtures,
with distinct output addresses; general aliasing, overflow and live allocator
ownership are outside this question.

Actual verifier image: Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63,
GCC 13.3.0/binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM/BPF target: 18.1.3, `v3`. This existing dirty test image is distinct
from WK's current L1 image and pristine upstream Linux. Its verifier/JIT and
budgets are unchanged for this experiment; the work limit remains 1,000,000.

## Result

| Form | Complete load | BPF slots | JIT bytes | Verifier work | States | Record bytes |
|---|---|---:|---:|---:|---:|---:|
| Original loops | E2BIG: 8,193 jumps | unmeasured | unrun | 68,736 | 857 | 48 |
| One step | accepted | 540 | 2,649 | 99,692 | 10,470 | 352 |
| Sixteen calls | accepted | 603 | 2,934 | 99,755 | 10,478 | 352 |

Complete named logs independently admit `zero_area_step` and the group.
All **6,070** separate native/eBPF comparisons pass: **46,796 ordered
reads/writes**, including **928 writes**, with unchanged neighboring bytes
and correct returns/outputs. Native coverage includes 48 larger replacements,
36 zero-offset ties, 148 better-aligned replacements, 1,889 retained ties and
1,881 smaller intervals. Outputs change in 30 eventual successes and 122
eventual failures. The two source stores always remain in their original order.

Single-step execution covers all three cuts: 4,002 allocation retries,
4,920 zero-bit word advances and 150 set-bit word advances. Each request's
retry count matches the model. All 9,398 pending prefixes pass; the largest
single-step request suspends 1,023 times. Sixteen-call grouping reduces pending
entries from 9,072 to 326 without changing the source trace.

[analysis.md](analysis.md), [measurements.csv](measurements.csv),
[boundaries.csv](boundaries.csv), [coverage.csv](coverage.csv),
[native.csv](native.csv), [cases.csv](cases.csv) and
[attempts.csv](attempts.csv) retain results and failed preparations. Raw
compressed artifacts are in `results/proto-percpu-zero-area-20261012-preflight/`
and `-01/` through `-05/`; execution is in `-04/`, complete named loads in `-05/`.

To reproduce into fresh result directories:

```sh
python3 experiments/proto/archive/loops/percpu-zero-area-verified-steps/run.py --out results/proto-percpu-zero-area-replay
python3 experiments/proto/archive/loops/percpu-zero-area-verified-steps/retry.py --raw results/proto-percpu-zero-area-replay --out results/proto-percpu-zero-area-replay-named
python3 experiments/proto/archive/loops/percpu-zero-area-verified-steps/extract.py --raw results/proto-percpu-zero-area-replay --retry results/proto-percpu-zero-area-replay-named
```

## What it teaches

The allocation retry must preserve a best interval already written even when
the eventual search fails. Equal-size candidates use the source's alignment
ordering, including its special treatment of offset zero. Recomputing a
global largest free interval or delaying all writes until success would change
Linux's behavior. The unchanged cut preserves those effects and admits all
three loop steps without a source cap or a verifier-budget change.

Typed access to live allocation maps and output storage, locking and compiled
re-entry remain open. This result adds no product rule, native-set entry,
whole-image batch, WK admission gain or performance claim. Next distinct
candidate: `pcpu_alloc_area`'s allocation/boundary bitmap writes and metadata
update order, subject to WK's completed native-set failure ranking.

## Compiler shape for U

The [exact shared cut, state and resumption description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.
