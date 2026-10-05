# P status (2026-10-05)

- Lane: C++ LLVM x86 instruction lifting and resumable loop splitting.
- Latest: memory BT32/64 register/immediate opcodes lift through LLVM MC;
  signed register bit-string offsets, immediate masking, carry outputs,
  unaligned loads, volatility and memory clobbers. Exact read rule retired.
- Eight native fixtures / 800,000 comparisons; eight unsupported fixtures
  remain unchanged. Frozen producer works with an empty template table.
- Paired dd9ff cut cohort: **761 -> 761 compiled (+0), 19 -> 19 stock
  admitted (+0), 19 -> 19 bound, 17 -> 16 clean running (observed -1)**.
  kernfs_active is uncalled; its admitted object is byte-identical.
- All admissions retained; 740 objects identical, 21 changed/rejected.
  All admitted objects identical. Changed rejects: cpumask offsets and
  diagnostic register/instruction renumbering; no root unblocked.
- All 19 bound together: 17 exercised / 3,096 calls / 17 existing sigaction
  fallbacks. BusyBox equals native, divergence -1; both real KVM exits zero.
  reusable_anon_vma retains 14 compiled calls / zero fallback.
- Summary `x86-bit-test.md`; raw `results/p-loop-next-20261005.tar.gz`.
  C++ census: 55 BT sites / 39 roots, all rebuilt; source-MC residue table
  covers 53 invalid-register roots, with undecodable bindings reported.
- R completed array round during this replay: **791 / 21 / 18** over 1,062
  roots (`9b5306aa`). This patch not measured on that newer pin; next baseline.
- Previous loop 6032268b: proven numeric-iterator ordinal guard; dd9ff
  761/18/16 -> 761/19/17, reusable_anon_vma newly admitted/running.
  Raw `results/p-iterator-range-20261005.tar.gz`; summary loop-iterator-range.md.
- Resumable loops: one natural scalar retry, integer/void result, scalar
  PHIs/snapshots and affine argument-pointer offsets, <=64 iterations/64 bytes.
  Prelude/effects initialize once; proven bounds use stock numeric iterators.
- Open: three tree walks/hrtimer_active, nested/multiple resumable loops,
  loaded/non-affine persistent pointers, borrowed stack and resource scopes.
- Next: rank remaining P failures on R's completed array pin; typed persistent
  state and address/range proofs. Architectural scopes Q, sections/exceptions U.
- Own completed outputs compressed, superseded objects/guest builds retired.
  R image reused; no large IR/images in raw; removed generators never called.
  No verifier changes/budget increases or custom JIT/interpreter/bytecode hiding.
