# Cut a real caller and its allocation callee together

**Question:** Does cutting only `pgdat_balanced` remove its stock proof-work
failure, or must the called `__zone_watermark_ok` loops also become steps?
Can the combined continuation preserve the callee's eventual Boolean result?

**Setup:** C++ LLVM 18 clones one saved caller/callee module. Compare the
original, caller-only cuts, and actual LLVM callee inlining followed by cuts
at all four backedges. Three stock Linux 7.1.8 KVM guests run native
comparisons and five BPF loads. No BPF entry executes.

**Result:** Original and caller-only cuts both reject at 8,193 jumps, after
143,376 and 324,061 processed instructions. Combined one-/four-/sixteen-step
variants admit at 787/750/798 instructions and 51/48/54 states. The record
is 472 bytes; the step has 468 instruction slots and 16 stack bytes.
All 6,720 native comparisons match source, a separate fixture predicate,
and the exact read sequence. There are 4,801 relocated pending returns,
including 1,536 in the inlined callee's loops.

**What it teaches:** Cutting a caller leaves a synchronous callee's proof
burden. Inlining the actual callee before cutting works for this selected
closure, with measurable code and record costs. Pending status is distinct
from source false: interpreting the first pending return as false would
give 577 wrong answers. Static argument storage must stay in the first
entry block; an earlier lowering failed BPF code generation on its placement.
Separate resumable call frames, current typed-pointer authority, live object
lifetime and same-context completion remain open.

[Analysis](analysis.md) and 15 adjacent CSVs cite
`results/proto-pgdat-inlined-steps-20261011/`, including both host failures.
The extracts total less than 1 MB; compressed raw is retained. No whole-image
batch, product change, canonical artifact copy or timing study.

```sh
python3 experiments/proto/archive/native-abi/pgdat-inlined-steps/run.py --out results/proto-pgdat-inlined-steps-NEW
python3 experiments/proto/archive/native-abi/pgdat-inlined-steps/extract.py --raw results/proto-pgdat-inlined-steps-NEW --out /tmp/pgdat-new-extract
```

The retained selected module and driver named in the analysis are required.
New extracts go elsewhere to preserve these published measurements.
