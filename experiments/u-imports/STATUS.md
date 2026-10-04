# U status (2026-10-04)

- The pre-P section pass drops nonexecution metadata, selects known CPU
  alternatives, and lowers scalar `EX_TYPE_UACCESS` loads. Raw:
  `results/u-sections-20261003/`.
- The per-function cut of the pinned 1,031-function BusyBox cohort gives
  855 compiled / 140 stock-admitted on the original matching image versus
  265 / 95 for whole closure. See `CLOSURE-CUT.md` and raw
  `results/u-closure-20261004/`.
- A bounded generated native kfunc set, wide-ABI retry selection, and
  admitted provider binding reach **868 compiled / 176 admitted**. The
  provider pass copies admitted exports into callers and re-verifies the
  combined program. See `PROVIDER-TAIL.md`, raw
  `results/u-provider-tail-20261004/`.
- Image-matched KOperation IDs removed three first registration barriers
  without changing admission. See `CUT-BARRIERS.md`, raw
  `results/u-cut-barriers-20261004/`.
- One generated syscall-hook kfunc set now supports const typed pointer
  arguments and RCU-tagged nullable results when matching BTF supplies
  qualifiers. The full four-vCPU KVM cut stays **868 / 176**; native
  permission falls **276 to 271**, exclusive map stays **20**, and
  KOperation permission stays **0**. See `CUT-TYPED-REGISTRATION.md`, raw
  `results/u-pointer-kfunc-20261004/`.
- Next: source-backed ownership and size contracts for deferred imports,
  missing-BTF native callees, and the 20 map lease cases. No new compiled
  export became admissible this round. Latest separate composed route:
  23 substituted / 20 exercised; runtime `D_L` was not rerun.
- Synthetic-entry admission is not live execution. Arena compatibility
  provides isolation, not verification.
