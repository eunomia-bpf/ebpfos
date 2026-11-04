# Preserve the best latency and its state index across a loop cut

## Question

Can the unchanged loop cut admit `find_deepest_state` while preserving the
running best latency, its matching index, filter order and earliest equal tie?
The unbindable-mount prototype listed this next target. Completed WK `163930Z`
records a jump-limit blocker on **841 overlapping BusyBox paths**;
[priority.csv](priority.csv) retains that selection. Native-aware admission
and re-ranking remain pending. No earlier deepest-state question was measured.

## Setup

One recursive extraction reads canonical LLVM 18.1.3 IR in place. LTO has
already specialized this named body to **three physical arguments**: driver,
device and maximum latency. The logical `forbidden_flags` argument is fixed to
`CPUIDLE_FLAG_TIMER_STOP` (4), and `s2idle` is false. The other logical variants
and idle callbacks are not tested. Native original means this exact extracted
specialization, not a hand-written copy of the five-argument C function.

The body has one loop, no real callee and no assembly. C++ observes its reads
and applies the [unchanged generic cut](../integer-parser-verified-steps/shape.cpp).
Separate four-vCPU, 1-GiB KVM guests run 3,563 plans. Native runs original and
observation-clone calls. An independent model ranks all eligible candidates
by decreasing unsigned latency, then increasing index, rather than reproducing
the source's running maximum. Compiled readers use the same private data.

Plans combine counts 0–10, increasing/decreasing/equal/unsorted/zero latencies,
limits at boundaries, disabled states and timer-stop states. Separate plans
check every flag bit and 64-bit disable values with nonzero high words.
Signed latency fields with high-bit values test their source's unsigned
comparisons; nine nonpositive-count plans are explicit diagnostics. No count
above the ten-slot array is executed. Index zero contains a decoy maximum;
it must remain unvisited. No callback is read or invoked.

Actual configured sizes: driver 1,088 bytes, device 640, state 104 and usage
row 48. Driver states begin at 24 and count at 1,064; device usage begins at
48. Latency and flags within a state are at 48 and 64. Canonical LLVM shares
the usage-row structural type with `arch_pebs_lbr_header`; current source-header
configuration alone cannot substitute for the extracted layout.

## Result

| Form | Admission / processed instructions | Comparisons | Pending returns |
|---|---|---:|---:|
| Uncut | 8,193-jump limit; 69,667 processed | unrun | unrun |
| One step per entry | admitted; 320 processed | 3,563 | 15,120 |
| Sixteen steps per entry | admitted; 389 processed | 3,563 | 0 |

Both steps and the group have complete named global checks with the
1,000,000-instruction limit unchanged. They use 191/254 BPF slots and
1,030/1,315 JIT bytes. All **7,126 comparisons and 91,294 ordered reads** match
separate native execution, zero errors. All **3,563 original calls** and their
observation clones match independent candidate ranking.

179 plans retain the earliest maximum tie; 76 select a latency with its high
bit set; 193 select exactly the latency limit. Across 18,162 visited candidates,
native traces distinguish 2,887 disable skips, 6,628 latency skips, 665 timer
skips and 7,982 winner updates. Disabled states do not read latency; candidates
failing the latency checks do not read flags. Index zero is never read.

Native reads independently recover **15,120 taken backedges**, matching every
single-step phase count. All pending prefixes preserve the result sentinel,
source bytes and read order. Maximum pending returns are eight per request;
the sixteen-call group completes every tested scan in one execution entry.
Done and invalid-phase re-entry preserve the complete record and input.

Actual existing image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM/BPF target: 18.1.3, `v3`. This dirty image differs from pristine upstream
and WK's current L1 image; verifier/JIT and budgets remain unchanged.

## Exact compiler shape for U

Cut the taken continuation edge from original block `30`
(`find_deepest_state.bb.5`) to block `9` (`find_deepest_state.bb.2`). The latch
first selects the retained or newly accepted latency/index pair, increments
the scan index and stores the successor PHIs. The equality exit at the saved
state count remains unchanged. This is one depth-1 loop and one cut, phase 1.

The unchanged record has 24 cells/192 bytes. Cells 0–2 supply driver pointer,
device pointer and the full 64-bit latency limit; 3 is unused, 4 is phase,
5 is result. Eighteen conservative spills retain captured arguments, sampled
count, scan index, best latency and its index, condition/selection values,
exit PHIs and cross-block header reloads. Existing full-width cells are reused;
no encoding is refined. The source i32 index is zero-extended at completion.

Phase 0 captures the arguments, reads count once and initializes best latency
and index to zero. Phase 1 resumes with the next index and the saved winning
pair; it must neither reset the best latency nor pair it with a different
index. It does not reread count or revisit earlier candidates. Completion
stores the result, sets phase 2 and returns 1. Pending returns 0 with the
result sentinel intact; already done returns 1; NULL record/invalid phase
returns 2. Sixteen finite ordinary calls share an entry; there is no added
source count cap. See the [shared demotion rule](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u).

## What it teaches

The running maximum and its winning index must survive together. Strict
latency improvement preserves the first equal tie; rejected candidates must
not update either value. Signed field spelling does not change the source's
unsigned comparison against its request and accumulated maximum.

The ten-slot type alone does not establish a bound on the loaded count.
Using that bound in a compiler rule requires proof from its producers; this
prototype adds no count assumption or bound-based lowering. Live table/device
lifetime, field contracts, actual caller admission and compiled runtime entry
remain open. No product change, native registration, new KOperation,
whole-image gain or timing is claimed. Next distinct BusyBox candidate:
`acpi_ps_get_arg`, subject to WK re-ranking and existing measurements.

[Analysis](analysis.md), [measurements](measurements.csv),
[comparisons](cases.csv), [native controls](native.csv),
[native edges](native-edges.csv), [boundaries](boundaries.csv),
[coverage](coverage.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-idle-deepest-20261013-preflight/`, `-01/`
and `-02/`. No failed build/guest attempt; `-02` has named loads only.

```sh
python3 experiments/proto/archive/loops/idle-deepest-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/idle-deepest-verified-steps/retry.py --raw results/<fresh-run> --out results/<fresh-named-run>
python3 experiments/proto/archive/loops/idle-deepest-verified-steps/extract.py --raw results/<fresh-run> --retry results/<fresh-named-run>
```

The runner reuses the compressed single-function preflight extraction; `--source`
accepts selected bitcode in gzip form. Canonical IR, BTF and images are never
copied. Python orchestrates/reports; C++ transforms LLVM and controls libbpf.
