# The memset widening: its differentials, run 2026-11-12

Two lowerings were committed earlier for the same defect — a 4 KiB clear
became a byte loop in the compiled body, which is what the fork attribution
saw as `kernel_init_pages` at 13.5% of compiled samples against 0.9% native:

- `0f41a7ec18` (tools/componentizer/idioms/memory_loops.cpp): a constant
  memset larger than 1,024 bytes is eight-byte stores and a byte tail.
- `60bd1cefa9` (tools/componentizer/plan/asm_function_lifter.h): a lifted
  `REP STOS` stores eight-byte words while the count is at least eight.

Their host differentials are what make the widening safe; both pass on the
current checkout:

| test | comparisons | what it covers |
|---|---:|---|
| `tools/componentizer/plan/test_asm_string_store.py` | **90,009** | REP STOS/MOVS widths 8/16/32/64, zero lengths, tails, unaligned destinations, guard bytes, returned operands, SP/EAX handling, pinned and identity cases; 9 exclusions and 2 SP exclusions are named, LLVM verifies the lifted IR, 7 fixtures reach BPF codegen |
| `tools/componentizer/plan/test_memset_loops.py` | **90,000** twice | a constant memset over 4,096 / 4,104 / 4,101 bytes and alignments 0–7, plus zero length, value truncation and guard bytes; the dynamic count paths (3 memset, 5 constant) are counted separately |

Both are native differentials: the same memory is written by the original
instruction and by the lifted form in one process, and the contents compared.
A byte-loop regression would leave the tail bytes right and only show up as
different guard bytes at the boundary, which both suites check.

Not claimed here: the guest-side effect. The widening's guest proof is
`experiments/correctness/widen` (native vs compiled, all zero over anonymous
pages 1..4096, `/dev/zero` lengths 0..9000 at offsets 0..8, and a tmpfs hole)
and the fork ratio in `experiments/perf/attribution` (1.386x → 1.135x after
the clear-page loop disappeared from the compiled body).
