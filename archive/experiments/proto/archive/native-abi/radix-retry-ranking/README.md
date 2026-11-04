# Radix-tree height does not bound restart work

**Question.** Does tree height bound `__radix_tree_lookup` when a reader sees
`RADIX_TREE_RETRY`, and can ordinary partial unrolling admit its saved body?

**Setup.** One selected WK unit, LLVM 18.1.3 and two canonical stock KVM
guests. Native compilation of its actual body is compared with a bounded
reader over private canonical-layout paths. Three volatile pointer-load
sites are instrumented to stage root publication before old-slot retry
marking. Compare full pointer-read arrays, answer and output pointers at
depths 1–11, 0–257 staged retries and budgets of 1/4/16 actions. Separately
load original and four-way partially unrolled bodies as global/static.

**Result.** All 4,500 native comparisons match, across 151,260 pending
returns. A height-sized cap stops 600 cases early; retaining old parent/slot
across root restart changes 360 outputs. Maximum: 2,838 descents through an
eleven-level path. Partial unrolling grows the root from 51 to 105 BPF slots;
both globals still fail the restart loop after 49 processed instructions.
Static controls instead fail an earlier scalar-memory access.

**What it teaches.** Finite descent depth supplies no bound on externally
driven restarts. Restart must clear parent and restore the root slot; output
pointers are published only on the source completion path. NULL may return
with updated outputs or leave them untouched. Static linkage can also lose
the global pointer contract. Native state transport is 56 bytes, with caller
output destinations retained separately.

**Scope and raw.** Synthetic synchronous publishers and private paths do
not establish Linux construction, concurrent RCU lifetime or BPF execution.
No generic continuation or WK fix is implemented. Raw:
`results/proto-radix-retry-ranking-20261011/`, compressed. See
[analysis](analysis.md) and eight adjacent CSVs.

```sh
python3 archive/experiments/proto/archive/native-abi/radix-retry-ranking/run.py --out results/<fresh-run>
python3 archive/experiments/proto/archive/native-abi/radix-retry-ranking/extract.py --raw results/<fresh-run>
```

The runner reuses the saved bitmap driver, memcmp loader/BTF reader and
atomic-OR KVM transport. Canonical IR, BTF and images are read in place.
