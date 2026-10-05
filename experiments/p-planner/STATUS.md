# P status (2026-10-05)

- Lane: C++ LLVM x86 instruction lifting and resumable loop splitting.
- Latest: numeric iterator ordinals carry LLVM's proven source range before
  rebuilding affine PHIs/addresses. Fixes a real unbounded stack-array read.
- Paired R dd9ff cut cohort (1,009 roots): **761 -> 761 compiled (+0),
  18 -> 19 stock admitted (+1), 18 -> 19 bound, 16 -> 17 clean running (+1)**.
  reusable_anon_vma: newly admitted; 14 actual compiled calls / zero fallback.
- All prior admissions retained; 701/761 objects byte-identical, 60 changed.
  chacha_permute's rejected terminal-store diagnostic only renumbers.
- All 19 reload/bind together; 18 exercised, 2,429 compiled calls;
  17 existing sigaction fallbacks; uncalled tracefs_d_revalidate excluded.
  BusyBox output equal / divergence -1; both four-vCPU / 3 GiB KVM exits zero.
- LLVM/Clang 18.1.3; frozen compiler eb543980 / kernel source dd9ff6c42.
  Same runtime image and final native identities; only the loop plugin changes.
- Native: 12,000 comparisons, including a three-element 32-bit stack array;
  12 large-bound/full-span/early-exit cases; LLVM verify and oversized case pass.
- Rebuilt all 83 numeric-iterator roots. Summary `loop-iterator-range.md`;
  raw `results/p-iterator-range-20261005.tar.gz`, including discarded host tries.
- Prior narrow MOV acfefffd: four byte/word store opcodes; two exact GS rules
  retired. 1.6M native comparisons; 994-root R6 paired compiled/admitted +0.
  Dynamic GS c007f949: 751 -> 764 compiled; admitted unchanged at 19.
- Loops: one natural scalar retry loop, integer/void result, scalar/aggregate
  PHIs, snapshots, affine argument-pointer offsets; <=64 iterations / 64 bytes.
  Prelude/effects initialize once; proven bounds use stock numeric iterators.
- Open: three tree walks / hrtimer_active infinite-loop rejects, nested/multiple
  resumable loops, loaded/non-affine persistent pointers, borrowed stack,
  oversized frames and resource scopes across yields. Other range proofs remain.
  Next: persistent typed state for those walks and R's next completed pin.
- Own completed results/objects compressed; superseded P kernel/builds retired.
  Active measurement reuses R's image; no large IR/images in raw.
- Removed product Python generators are neither restored nor called.
  No verifier semantics/budget changes, custom JIT/interpreter or bytecode hiding.
