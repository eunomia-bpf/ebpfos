# U status (2026-10-05)

- The pre-P section pass drops metadata, selects CPU alternatives, and lowers
  scalar `EX_TYPE_UACCESS` loads. Raw: `results/u-sections-20261003/`.
- Per-function cut initially gave 855 compiled / 140 admitted, versus
  265 / 95 for whole closure. See `CLOSURE-CUT.md`.
- One generated syscall-hook kfunc set accepts BTF-qualified const arguments
  and RCU-tagged nullable returns. Ownership contracts remain absent for
  mutable arguments and other pointer returns. See `CUT-TYPED-REGISTRATION.md`.
- Closing libbpf's writable arena preparation mapping before load moved
  869 / 190 to 869 / 205, with exclusive-map first barriers 25 to 0. See
  `MAP-LEASE.md`; raw `results/u-map-lease-20261004/`.
- Per-root source fallback for denied native imports moved the same cut from
  **872 compiled / 205 admitted to 872 / 223** in nine four-vCPU KVM batches.
  Native-permission first barriers fell **105 to 87**; exclusive map and
  KOperation barriers stayed **0**. See `DENIED-TARGETS.md`; raw
  `results/u-denied-targets-20261004/`.
- Generic map-export normalization removed 120 static-map linkage failures.
  See `LOADER-MAP-EXPORTS.md`; raw `results/u-loader-map-20261004/full/`.
- Of 224 admissions, **117 are source-bearing / 106 probe-only**. Four of 11
  denied-call edges have a source-bearing provider. See
  `SOURCE-PROVIDER-FRONTIER.md`; raw `results/u-source-provider-20261004/`.
- A tracepoint fallback in libbpf's global-data probe moved the same cohort
  **891 / 208 to 891 / 224** in nine four-vCPU KVM batches. Invalid-map-FD
  first barriers fell **133 to 0**; native permission rose to 165 as later
  failures surfaced. See `GLOBAL-DATA-PROBE.md`; raw
  `results/u-global-data-probe-20261004/`.
- M3 plus exact-image BTF yields 3,325 scalar field candidates. Exact
  writer/source projection selects 315 rows for 140 compiled single-owner
  programs; 14 multi-owner programs are excluded. No write grant exists yet.
  See `FIELD-DECLARATIONS.md`; raw `results/u-owned-fields-20261004/`.
- Nine four-vCPU KVM batches reran the cut: **891 compiled / 224 admitted**,
  native permission **165**, exclusive map **0**, unregistered effect **0**.
  An RCU-spliced pass was recovered by `LOAD_RESULT 0`; raw
  `results/u-program-fields-20261005/`.
- Kernel `953b1ab38` passes program context to the standard field-access
  callback; no write grant yet. Raw compile: `results/u-field-hook-20261005/`.
- Next: bind exact field rights at load time, then source-backed native effects.
- Synthetic-entry admission is not live execution. Arena compatibility
  provides isolation, not verification.
