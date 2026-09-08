# Preserve source pointer-load alignment

Runtime pointer-load lowering forced align 1 for every source load, including
aligned volatile reads. It now groups helpers by their actual alignment and
volatility, retaining implicit ABI alignment without inventing a numeric value.

Executed evidence:
- 49 focused tests passed in 6.663 seconds. The regression uses real clang BPF
  code generation and checks aligned, explicitly unaligned and implicit loads.
- The same align-8 volatile input compiled through the old lowering produces
  eight BPF byte reads; the corrected lowering produces one BPF 64-bit read.
  Exact lowered IR and opcode results: compiler-differential.json.
- Full source-image and portal regeneration passed. The image has four loader
  groups (ordinary align 8/16/64 and volatile align 8), each containing one
  64-bit read and a return. The groups cover 1,664 source loads, 71 volatile.
  These counts do not measure OS replacement or workload execution.
- Request regeneration passed: 1,465 components, 146,654 instructions,
  7,334 compiler calls.
- Real four-vCPU compiler KVM FAILED after 18 instructions: the actual loaded
  boot pointer remains scalar, and pcpu_setup_first_chunk's offset-56 field read
  at trace 142407 is rejected. No JIT artifact or BusyBox success.
  Raw output: results/upstream-jit-busybox-compiler-20260908-aligned-pointer-loads-v58/.

The change fixes load width semantics. It does not supply the still-missing
boot-object identity, bounds or write authority, or remove other projections.
