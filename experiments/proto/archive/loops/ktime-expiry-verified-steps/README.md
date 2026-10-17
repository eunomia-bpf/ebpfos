# Expiry conversion writes only after sequence validation

## Question

Can the unchanged loop cut admit `ktime_expiry_to_cycles` while preserving
both clock-ID checks, the validated time sample and the delayed output write?
The descriptor-table prototype listed this target. Completed WK `163930Z`
records a loop rejection on **842 overlapping BusyBox paths**;
[priority.csv](priority.csv) retains that selection. The matching-image
native-set ranking remains pending.

The earlier coarse-clock prototype writes timestamps before sequence
validation. This function writes one cycle value only after validation,
and returns false without touching it if either clock-ID check fails.
Its conversion also clamps negative and excessive expiry deltas.

## Setup

One recursive extraction reads canonical LLVM 18.1.3 IR in place. Reuse the
landed assembly plugin for PAUSE and compiler barriers, then the unchanged
[generic loop cut](../integer-parser-verified-steps/shape.cpp). No new
KOperation, retry cap or carried-state representation is introduced.
[layout.csv](layout.csv) records the actual source read offsets.

Separate four-vCPU, 1-GiB KVM guests run native and compiled controls. Across
420 plans, a native observation clone and checked private compiled readers
follow identical scripted sequence-count/clock-ID schedules. Both accepted
forms compare every ordered trace prefix, final clock image, result and
output. The uninstrumented original runs separately on each plan's initial
and final stable snapshots: 840 calls checked against an independent wider
arithmetic model. Original native code retains its assembly and barriers;
no native function supplies a compiled operation.

These are controlled reader schedules, not concurrent Linux writers. Original
stable calls and scheduled clone comparisons are reported separately. The
private clock-ID values are test data, not an installed hardware clocksource.
Arithmetic inputs vary expired/equal/future deadlines, caps 0/1/1,000,000,
multipliers 0/1/3/1,024/UINT32_MAX, shifts 0/1/31/63 and unsigned cycle wrap.
The configured product and signed difference stay in range. Schedules include
odd waits, failed validations, early ID mismatch, and ID change during retry.

## Result

| Form | Admission / processed instructions | Schedule comparisons | Pending returns |
|---|---|---:|---:|
| Uncut | infinite loop at instruction 30; 128 processed | unrun | unrun |
| One step per entry | admitted; 436 processed | 420 | 3,760 |
| Sixteen steps per entry | admitted; 501 processed | 420 | 226 |

Both steps and the sixteen-call group have complete named global checks,
with the 1,000,000-instruction limit unchanged. They contain 320/383 BPF slots
and 1,651/1,936 JIT bytes. All **840 compiled schedule comparisons** preserve
20,220 reads and 760 writes, zero errors. All **840 original-native stable
calls** match their arithmetic models; scheduled native outputs match the
original on each final stable image. Initial and final original results differ
in 35 plans, retained rather than folded into one oracle.

All **3,986 pending returns leave output and completion result untouched**.
Both clock-ID failure paths finish with output unchanged. A successful call
writes exactly once, after a matching validation. Single steps execute 210
outer retry and 3,550 inner wait backedges. Maximum pending returns are 1,169
versus 73 per request; grouping reduces entries without truncating work.
Complete and invalid-phase re-entry checks preserve the full record and image.

Actual existing image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM/BPF target: 18.1.3, `v3`. This dirty image differs from pristine upstream
and WK's current L1 image; verifier/JIT and budgets remain unchanged.

## Exact compiler shape for U

Cut the failed-validation edge from source block `15` to `.preheader1`,
and the still-odd edge from `.preheader` to itself. The first enters phase 1;
the second phase 2. Initial entry into the odd wait is not a backedge.
Sequence loads, barriers and predecessor stores stay before each pending
return; source exits and the successful validation edge are unchanged.

The shared cut uses 27 cells/216 bytes, including 21 full-width spills.
Appending the original output word gives a 28-cell/224-byte record. Cell 0
holds the requested ID, 1 is unused, 2 the absolute expiry, 3 the fixture input
address, 4 the phase, and 5 the Boolean result. Cells 6–26 hold demoted
cross-block values: captured arguments, the sampled sequence, clock fields,
source predicates and exit PHIs. Cell 27 is the output word. This is the
existing representation, with no encoding refinement.

Phase 0 enters the original capture and early ID check. Phase 1 starts a new
sequence attempt; phase 2 resumes the odd wait without replaying earlier
reads. The request arguments remain captured. The ID is checked again after
an even sequence is obtained. Only successful validation reaches arithmetic
and the output store. Pending returns 0; completion stores the source Boolean,
sets phase 3 and returns 1. Already complete returns 1; NULL/invalid phase
returns 2. Sixteen finite ordinary calls share an entry. See the
[exact shared demotion and resumption rule](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u).

## What it teaches

A retry cut preserves the source's output boundary; pending does not itself
imply either written or unwritten output. Here the output stays untouched
until validation succeeds, unlike the earlier coarse-clock function. The
second ID check can finish a retry without a conversion or write. Preserving
only the final arithmetic would miss both behaviors.

Live timekeeper authority, writer ordering, execution context and compiled
runtime re-entry remain open. No native registration, product change,
whole-image gain or timing is claimed. Next distinct BusyBox candidate:
`__region_intersects`, subject to WK re-ranking and existing measurements.

[Analysis](analysis.md), [measurements](measurements.csv),
[comparisons](cases.csv), [native controls](native.csv),
[boundaries](boundaries.csv), [coverage](coverage.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-ktime-expiry-20261012-preflight/` and `-01/`
through `-03/`. `-01` retains the wrapper-observation preparation failure;
`-02` has execution evidence; `-03` has exact-object named loads only.

```sh
python3 experiments/proto/archive/loops/ktime-expiry-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/ktime-expiry-verified-steps/retry.py --raw results/<fresh-run> --out results/<fresh-named-run>
python3 experiments/proto/archive/loops/ktime-expiry-verified-steps/extract.py --raw results/<fresh-run> --retry results/<fresh-named-run>
```

The runner reuses the retained single-function extraction from preflight.
Canonical IR, BTF and images are never copied; Python orchestrates and reports,
while C++ transforms LLVM and controls libbpf. All prototype code remains here.
