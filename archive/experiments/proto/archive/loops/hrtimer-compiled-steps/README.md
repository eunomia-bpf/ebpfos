# Compile the timer reader's retry steps

**Question:** Can cutting both loop backedges of the saved `hrtimer_active`
LLVM body admit it under unchanged stock limits while retaining its answer
and reads across sequence and timer-base changes?

**Setup:** C++ LLVM 18 spills values across blocks, cuts the odd-sequence
wait and outer validation retry, and emits ordinary separately verified
functions. Groups call the same step up to 1, 4 or 16 times. Three KVM guests
boot stock Linux 7.1.8 #10: two run native builds of the saved source and
compiled steps on staged private objects; one loads four BPF objects.

**Result:** The original rejects at instruction 14, after 78 processed
instructions. The steps admit at 173/188/236 processed instructions and
15/17/23 total states. All 120 final native cases match the source answer
and exact address/value/width read trace. The unoptimized record is 120
bytes; 1,772 pending returns resume from different allocations. Restarting
at the source entry produces nine wrong answers. Three permanently odd
sequence controls remain pending after 64 groups without writing an answer.

**What it teaches:** The odd wait retains its selected base even when the
timer changes base. Pending is separate from the source's Boolean result;
35 pending cases eventually return true. A compiler quantum can bound each
submitted function without inventing a source completion condition. Typed
pointer authority, real concurrent writer ordering and legal kernel context
transport remain unmeasured here. No BPF entry executes or WK gain is claimed.

**Analysis, data and raw:** [analysis.md](analysis.md) cites
`results/proto-hrtimer-compiled-steps-20261011/`, including the failed host
build and both native runs. Adjacent CSVs retain the key data; raw is
compressed and retained. No product edit, canonical image/IR/BTF copy,
timing-methodology study or whole-image batch.

```sh
python3 experiments/proto/archive/loops/hrtimer-compiled-steps/run.py --out results/proto-hrtimer-compiled-steps-NEW
python3 experiments/proto/archive/loops/hrtimer-compiled-steps/extract.py --raw results/proto-hrtimer-compiled-steps-NEW --out archive/experiments/proto/archive/loops/hrtimer-compiled-steps
```

Reproduction reads the retained selected IR and compiler from earlier
prototype raw paths documented in the analysis. It does not read or compile
the whole image. Extract a new run to another directory to retain this
publication's measurements.
