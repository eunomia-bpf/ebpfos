# U status (2026-10-04)

- The pre-P section pass drops nonexecution metadata, selects known CPU
  alternatives, and lowers scalar `EX_TYPE_UACCESS` loads. Raw:
  `results/u-sections-20261003/`.
- Per-function cut on the pinned 1,031-function BusyBox cohort initially gave
  855 compiled / 140 stock-admitted on its matching image, versus 265 / 95
  for whole closure. See `CLOSURE-CUT.md`.
- One bounded generated syscall-hook kfunc set accepts BTF-qualified const
  pointer arguments and RCU-tagged nullable returns. The matching BTF lacks
  ownership contracts for other pointer returns and mutable arguments. See
  `CUT-TYPED-REGISTRATION.md`.
- Closing libbpf's writable arena preparation mapping before load moved
  869 / 190 to 869 / 205, with exclusive-map first barriers 25 to 0. See
  `MAP-LEASE.md`; raw `results/u-map-lease-20261004/`.
- Per-root admitted-provider targets moved the latest cut from 869 / 205
  to 872 / 205. See `PROVIDER-TARGETS.md`; raw
  `results/u-provider-lease-20261004/`.
- Per-root source fallback for denied native imports moved the same cut from
  **872 compiled / 205 admitted to 872 / 223** in nine four-vCPU KVM batches.
  Native-permission first barriers fell **105 to 87**; exclusive map and
  KOperation barriers stayed **0**. See `DENIED-TARGETS.md`; raw
  `results/u-denied-targets-20261004/`.
- Provider feedback on 17 rejected roots gave no new admissions. See
  `PROVIDER-FEEDBACK.md`; raw `results/u-provider-feedback-20261004/`.
- Generated registration now requires explicit BTF buffer bounds and handles
  RCU-tagged const arguments. A paired full KVM run stays **872 / 223** with
  **87 / 0 / 0** native/map/KOperation first barriers. Six unsized native
  imports leave the bounded set. See `CUT-BOUNDS.md`; raw
  `results/u-register-audit-20261004/`.
- The cut loader now stages old local map definitions through the generic
  map-export normalizer. Full KVM stays **872 / 223**; static-map linkage
  falls **120 to 0**, exposing 100 native-permission, 130 invalid-map-FD,
  and zero ownership/KOperation first barriers. See `LOADER-MAP-EXPORTS.md`;
  raw `results/u-loader-map-20261004/full/`.
- The 223 admitted objects have 1,077 static native sites; latest composed
  route remains 23 substituted / 20 exercised, with `D_L` not rerun.
- Next: source-backed native import effects, then exception-table classes.
- Synthetic-entry admission is not live execution. Arena compatibility
  provides isolation, not verification.
