# U status (2026-10-06)

- Current canonical pin: 6531fb1b5, 1,006 BusyBox-executed functions,
  Clang/LLVM 18.1.3, per-function native cut and standard stock verifier.
- Latest provider KVM round: 791 compiled /24 admitted and bound /21 clean
  exercised, versus matched U control 790 /22 /20. Two can_vma_merge roots
  move past load and run; their shared helper's separate entry is uncalled.
  No admission lost. Concurrent I ABI fallback work contributes to this
  recipe; the alias rule itself affects no calls in the canonical input.
- Native permission 234 unchanged: two cleared rows offset by two new
  permission diagnostics. Container offsets 120, distinct-kfunc limit 18,
  KOperation permission 3 all unchanged. No verifier budgets raised.
- Composed: 2,148 compiled calls, zero fallbacks, equal BusyBox stdout,
  no first divergence. Dynamic native-call D_L remains unavailable.
- Admitted providers bind 63 edges; static native candidates 43,025->42,972.
  All 791 objects stock-loaded and all 24 admissions composed together;
  59 affected roots rebuilt, 947 matching-image outcomes retained.
- C++ cut/inventory now follows non-interposable LLVM alias chains.
  Closure, native import and admitted-provider regression passes.
- Raw: results/u-providers-6531-20261006.tar.gz; PROVIDERS-6531.md.
  Initial raw-linker-name trial is excluded; corrected C++ identity input
  restores all 18 call-limit failures hidden by that trial's extern errors.
- Generated COMMON image remains 172 native +4 context +77 other =253 IDs.
  get_symbol_offset is newly generated but not registered in this image;
  it is not a first failure. Full native import coverage is not claimed.
- Read-only closure registration previously gave no current-pin gain;
  READONLY-CLOSURE.md, results/u-readonly-closure-20261006.tar.gz.
  Earlier old-pin COMMON permission 250->221: REGISTRATION-COMMON.md.
- One own active kernel build remains; completed results/IR are compressed.
  Kernel/LTO and KVM use shared locks; four workers, guests at 2 GiB.
- Next: generate missing mutation/context/lifetime import contracts;
  then container ownership writes. Preserve the stock verifier and limits.
