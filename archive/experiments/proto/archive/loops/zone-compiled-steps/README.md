# Compile the allocation watermark loops into steps

**Question:** Can cuts at both backedges of the actual saved
`__zone_watermark_ok` body admit it independently under unchanged stock
limits, retaining its argument captures and source reads?

**Setup:** C++ LLVM 18 spills cross-block values, cuts the allocation-order
and migration-type loops, and emits ordinary separately verified step/group
functions. Five KVM guests use stock Linux 7.1.8 #10. Native builds of the
saved source and transformed bodies run on private original-layout zones;
seven BPF loads include the failed first lowering. No BPF entry executes.

**Result:** Original: 8,193 jumps, 323,447 processed instructions. Corrected
steps: admitted at 342/357/405 instructions and 18/20/26 states for groups
1/4/16. All 45,864 final native comparisons match the source, a separate
allocation predicate, and exact address/value/width read traces. The record
is 272 bytes; 52,787 pending returns resume from different allocations.
Three argument-mutation controls match, while fresh-entry restart gives
three wrong answers.

**What it teaches:** A smaller function can retain every source loop visit
without importing a caller's order bound. The first lowering lost record
pointer bounds by storing an interior address in a u64 cell; deriving that
address from the current checked record repairs admission. Kernel object
addresses, lifetime, allocator consistency and kernel-context transport
remain separate obligations. This is one historical saved body's result,
with no product rule or WK gain.

[Analysis](analysis.md) and 19 adjacent CSVs cite
`results/proto-zone-compiled-steps-20261011/`, including failed loads and both
native runs. CSV extracts together are below 1 MB; compressed raw is retained. No whole-image
batch, canonical IR/BTF/image copy or timing-methodology study.

```sh
python3 experiments/proto/archive/loops/zone-compiled-steps/run.py --out results/proto-zone-compiled-steps-NEW
python3 experiments/proto/archive/loops/zone-compiled-steps/extract.py --raw results/proto-zone-compiled-steps-NEW --out /tmp/zone-new-extract
```

Reproduction needs the retained selected IR and compiler raw paths named in
the analysis; canonical inputs are read in place. Extract new runs elsewhere
to preserve these published measurements.
