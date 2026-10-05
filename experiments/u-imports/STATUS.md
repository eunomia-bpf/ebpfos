# U status (2026-10-05)
- The section pass drops metadata, selects CPU alternatives and lowers scalar `EX_TYPE_UACCESS` loads; raw `results/u-sections-20261003/`.
- The per-function cut began at 855 compiled / 140 admitted, versus 265 / 95
  for whole closure. See `CLOSURE-CUT.md`.
- One generated syscall-hook kfunc set accepts BTF-qualified const arguments
  and RCU-tagged nullable returns. Mutable effects and other pointer returns
  lack BTF ownership contracts. See `CUT-TYPED-REGISTRATION.md`.
- Arena preparation moved 869/190 to 869/205; source fallback moved 872/205
  to 872/223. See `MAP-LEASE.md` and `DENIED-TARGETS.md`.
- Map-export normalization removed 120 static linkage failures; see `LOADER-MAP-EXPORTS.md`.
- A global-data probe fix moved 891 / 208 to **891 / 224** on the pinned
  1,031-function, exact-image cut. Native permission first failures are
  **165**, exclusive map **0**, unregistered effect **0**. Raw:
  `results/u-program-fields-20261005/`.
- Kernel `e07ffd605` adds declared scalar field rights through the standard
  BTF checker. A four-vCPU guest admitted one write and rejected a pointer
  write. See `FIELD-ACCESS-LOAD.md`; raw `results/u-field-access-20261005/`.
- C++ authority emits BTF registration, import status and M3 field rows;
  indirect targets use fallback/provider binding. See `CUT-AUTHORITY-CPP.md`.
- Matching-layout BTF IDs grew field candidates 381/153→423/160
  rows/programs; four-vCPU guest load: `results/u-field-handoff-20261005/`.
- The C++ cut now marks denied native declarations without source as
  unavailable per root and continues the batch. Host fixture passed; the
  current 1,031-unit cut has 0 such edges among 3,881 native candidates.
  Raw `results/u-unavailable-import-20261005/`.
- Unified extraction consumes C++ authority and field tables. Indirect
  declarations enter its import manifest: 51 versus 2 on three roots, with
  1/3 built in both versions. Raw: `results/u-authority-paired-20261005/`.
- BTF classification of 1,507 imports separates 590 mutable-pointer and
  113 effect-unknown void returns from 728 ambiguous rows. The 80 syscall
  entries are unchanged; raw hook has zero. Raw `results/u-void-authority-20261005/`.
- Kernel `aa8878771` consumed 80 generated kfunc entries in a full link.
  Four-vCPU guest denied ordinary syscall and admitted component
  `get_random_u64`; raw `results/u-generated-kfunc-final-20261005/`.
- Callback cut 1,367→807; 839 roots hit assembly `write_ibpb`. C++ reads
  224 guest admissions; authority-first finds 32 viable edges, seven new.
  Focused recut binds one export but fails entry; 24 earlier units built 0/24.
  Canonical stays 13/1,031; admission/composition unmeasured. Raw:
  `results/u-provider-cpp-20261005/`, `results/u-provider-guest-table-20261005/`.
  Next: typed assembly import effects; `results/u-callback-cut-20261005/`.
