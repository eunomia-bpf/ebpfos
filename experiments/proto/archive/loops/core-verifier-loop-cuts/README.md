# Basic-block cuts in real core loops

**Question:** Do independently verified scalar basic blocks or unrolling a
source-bounded inner loop admit WK's largest core limit failures?

**Setup:** Four actual bodies from the canonical Linux IR, selected by name
from WK's prepared image. LLVM 18.1.3/BPF v3 and WK's saved `181917Z` compiler;
four one-vCPU KVM guests boot the canonical Linux 7.1.8 #10 image in place.
Verifier semantics and budgets remain unchanged. Nineteen load attempts;
no test entry executes. The compiler control moves eligible integer-only
basic-block payloads into BTF globals, retaining PHIs, branches, loops and
every source effect. A second control unrolls only a small, LLVM-proven
upper bound. Details and limitations are in [analysis.md](analysis.md).

**Result:** Zero kernel-body admission gains; all three outlined scalar
blocks admit independently. [Verdicts and states](admission.csv):

| Actual body / control | Body instruction slots | Processed instructions | Total states | First limit |
|---|---:|---:|---:|---|
| `xas_find_marked`, original → cut | 328 → 273 | 130 → 132 | 10 → 10 | infinite loop |
| `hrtimer_active`, unchanged by cut | 74 | 78 | 7 | infinite loop |
| `__zone_watermark_ok`, original → cuts | 156 → 135 | 323,447 → 323,443 | 3,854 → 3,854 | 8,193 jumps |
| `__zone_watermark_ok`, upper-bound unroll | 170 | 81,955 | 907 | 8,193 jumps |
| `pgdat_balanced`, real callee linked, original → callee cuts | 267 → 267 | 143,376 → 143,376 | 1,560 → 1,560 | 8,193 jumps |

The 1,000,000 processed-instruction limit is never the first stop here.
Larger diagnostic buffers recover independent named-body rejections for
both allocation functions; the saturated 8 MiB logs do not retain those
verdicts. Two initial `pgdat_balanced` loads stop on a missing real callee;
linking its actual body repairs that setup, without a stub.

**What it teaches:** Smaller functions can retain the same unresolved loop.
The XArray walk needs structural progress; the timer retries depend on
external updates. Unrolling the three-visit allocation loop lowers explored
work substantially, but the outer loop still exhausts pending jumps.
LLVM's outer-loop maximum is 2,147,483,659 because an unsigned argument
becomes a signed index; that is not a valid Linux request size or a useful
standalone source contract. Full boundary splitting would also transport
pointer facts: the largest XArray edge has fourteen live values, six
pointers and 87 packed bytes. These are [static costs](canonical-core-boundaries.csv),
not executed transport or re-entry timings.

**Analysis and raw:** This README and [analysis.md](analysis.md) analyze
`results/proto-core-verifier-loop-cuts-20261010/`. Nine adjacent CSVs retain
the key data, together 35,941 bytes. Compiler inputs/outputs, stock logs,
KVM serial streams and generated work are compressed there. Raw remains
until publication; no canonical IR/BTF/image copy, product edit or
whole-image compilation batch. The timing series is closed. The next
coordinator question is the canonical list/tree writer and construction
invariant study.

Reproduce with an available WK compiler and prepared image:

```sh
python3 experiments/proto/archive/loops/core-verifier-loop-cuts/run.py --out results/proto-core-verifier-loop-cuts-NEW --compiler .build/wk-whole-kernel/20261010T181917Z
python3 experiments/proto/archive/loops/core-verifier-loop-cuts/followup.py --out results/proto-core-verifier-loop-cuts-NEW --compiler .build/wk-whole-kernel/20261010T181917Z
python3 experiments/proto/archive/loops/core-verifier-loop-cuts/final-control.py --out results/proto-core-verifier-loop-cuts-NEW --compiler .build/wk-whole-kernel/20261010T181917Z
python3 experiments/proto/archive/loops/core-verifier-loop-cuts/extract.py --out results/proto-core-verifier-loop-cuts-NEW
python3 experiments/proto/archive/loops/core-verifier-loop-cuts/classify.py
```

The default snapshot reuses the published historical WK cohort; it does not
claim a new whole-image result. `run.py --wk-run <completed-run>` can instead
select from a retained completed report. The first run's stopped inventory
reader and original scripts remain alongside the corrected lazy lookup.

The [ranked core readback](core-readback.md) and [CSV](core-readback.csv)
join the already measured scheduler, timekeeping, allocator and list/tree
answers. `python3 readback.py` verifies the small retained extracts without
repeating a compiler or KVM run; original failed outlining controls remain.

The [core and RT handoff](handoff.md) checks sixteen separate-guest core
forms against retained extracts and reproduces the completed 8/32/128-entry
runtime timings from compressed KVM output. It distinguishes historical
caller ranks, later WK blockers and unavailable original raw paths.

The [next BusyBox closure-layer handoff](busybox-next-layer.md) joins all six
selected loop-bound/limit entries to twelve accepted forms and 6,904
separate-native comparisons. Their READMEs give the exact cut, saved state
and resumption shape for U; existing questions are not rerun. It retains
`strcmp`'s entry-context primitive limitation and WK's hypothetical ranks.
