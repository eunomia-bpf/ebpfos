# U status (2026-10-05)
- The pre-P section pass drops metadata, selects CPU alternatives and lowers
  scalar `EX_TYPE_UACCESS` loads. Raw: `results/u-sections-20261003/`.
- The per-function cut began at 855 compiled / 140 admitted, versus 265 / 95
  for whole closure. See `CLOSURE-CUT.md`.
- One generated syscall-hook kfunc set accepts BTF-qualified const arguments
  and RCU-tagged nullable returns. Mutable effects and other pointer returns
  lack BTF ownership contracts. See `CUT-TYPED-REGISTRATION.md`.
- Closing the arena preparation mapping moved 869 / 190 to 869 / 205 and
  exclusive-map failures 25 to 0. See `MAP-LEASE.md`.
- Per-root source fallback moved 872 / 205 to 872 / 223 and native permission
  failures 105 to 87. See `DENIED-TARGETS.md`.
- Map-export normalization removed 120 static linkage failures. See
  `LOADER-MAP-EXPORTS.md`.
- A global-data probe fix moved 891 / 208 to **891 / 224** on the pinned
  1,031-function, exact-image cut. Native permission first failures are
  **165**, exclusive map **0**, unregistered effect **0**. Raw:
  `results/u-program-fields-20261005/`.
- Of 224 admissions, 117 have source bodies and 106 are probes; one lacks a
  syscall entry. Four of 11 denied edges have source-bearing providers. See
  `SOURCE-PROVIDER-FRONTIER.md`.
- M3 generated 3,325 scalar candidate fields; exact writer/source projection
  gave 315 rows for 140 programs. Image-layout rebasing kept 286 rows for
  134 programs. These are candidates, not proof of exclusive ownership.
- Kernel `e07ffd605` adds administrator-declared per-program scalar field
  rights through the standard BTF access callback. A focused four-vCPU guest
  passed one declared scalar write, then rejected a pointer write. Paired
  891-object KVM diagnostics were **222 / 222 admitted**, zero change; 127
  frozen objects have stale numeric kfunc IDs on that rebuilt image, so the
  exact-image **891 / 224** remains the canonical metric. See
  `FIELD-ACCESS-LOAD.md`; raw `results/u-field-access-20261005/`.
- No BTF-only eligible denied import; see `IMPORT-WALL-20261005.md`.
- Source filter removes four probe-only bindings; all 75 compiled retries
  failed KVM load. See `SOURCE-PROVIDER-SELECTION.md`.
- C++ cut authority emits 20,536 BTF names, matching kfunc IDs, 3,205
  source-backed fallbacks and 307 field candidates; see `CUT-AUTHORITY-CPP.md`.
- Raw tracepoint field declarations pass a focused 4-vCPU KVM load, control
  denied and exact BTF scalar grant admitted; see `RAW-TRACEPOINT-FIELDS.md`.
- Raw hook defers 63 BTF-eligible names; next: typed registration and unified KVM.
- Synthetic admission is not live execution; arena isolation is not verification.
