# Unfolding a source-bounded core bitmask loop

**Question:** Can full unfolding of the finite bitmask loop in
`hrtimer_bases_first` admit its real body under unchanged stock limits?

**Setup:** One canonical Linux body, using the archived WK `035509` lowered
unit from the earlier [exact-count experiment](../../../../u-imports/bit-iteration-20261010.md).
LLVM 18.1.3/BPF v3; original, 32-visit unfolding, and unfolding with CFG/SSA
cleanup. The bound follows from clearing the lowest currently set bit of a
32-bit mask. Every early exit and source memory effect remains. A generic
C++ loop cloner takes that manually established bound as an experimental
premise; automatic recognition is still needed before any product use.

**Result:** The original rejects for an infinite loop. Both unfolded bodies
admit in a stock, one-vCPU KVM guest, including independent named-function
verification. [Key verifier data](admission.csv):

| Body | BPF slots | Processed instructions | Total states | Verdict |
|---|---:|---:|---:|---|
| Original | 139 | 151 | 12 | Infinite loop at instruction 68 |
| Unfolded | 2,717 | 21,908 | 1,259 | Admitted |
| Unfolded, cleanup | 2,693 | 20,170 | 1,380 | Admitted |

All three use 24 stack bytes. The canonical image cannot execute syscall
programs through test-run (`-524`). Separately, the existing L1 test image
executes each admitted variant on all 256 valid timer masks and 16 value
patterns: **4,096 native/BPF comparisons per variant, zero differences**.
That execution image is explicitly different from the stock admission image.

**What it teaches:** A source termination fact can become ordinary acyclic
code that the verifier accepts, at about 19 times the original code size.
This succeeds where the earlier exact-count variants exhausted proof budgets.
It applies to this finite mask walk, not external retries or pointer-tree
termination. One scoped body admits; no whole-image gain, product change,
performance claim or general equivalence proof follows.

[Analysis](analysis.md), [comparison data](differential.csv),
[guest identities](guests.csv), [layout](layout.csv), [transformation](transform.csv).
Five adjacent CSVs retain the small key data. Raw:
`results/proto-core-mask-unfold-20261011/`, compressed logs, objects, source
snapshots and work archives; failed execution attempts remain. Canonical
IR/BTF/images were read in place; no whole-image compilation/load batch.

Reproduce while the retained input archive and test image are available:

```sh
python3 experiments/proto/archive/loops/core-mask-unfold/run.py --out results/proto-core-mask-unfold-NEW
python3 experiments/proto/archive/loops/core-mask-unfold/differential.py --out results/proto-core-mask-unfold-NEW --label differential
python3 experiments/proto/archive/loops/core-mask-unfold/differential.py --out results/proto-core-mask-unfold-NEW --label differential-corrected
python3 experiments/proto/archive/loops/core-mask-unfold/differential.py --out results/proto-core-mask-unfold-NEW --label differential-l1 --image .build/wk-typed-store-094d11884/image/arch/x86/boot/bzImage
python3 experiments/proto/archive/loops/core-mask-unfold/extract.py --out results/proto-core-mask-unfold-NEW
```

The current harness has the corrected test-run options; reproducing the first
harness mistake is unnecessary. Both canonical comparison commands above now
reach the same unsupported API result, retained for the extractor's historical
attempt labels. The extractor writes CSVs beside this README.
