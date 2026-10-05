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
- Matching-layout BTF IDs grew candidates from 381/153 to 423/160
  rows/programs; a four-vCPU guest loaded a generated file. Raw:
  `results/u-field-handoff-20261005/`.
- The C++ cut now marks denied native declarations without source as
  unavailable per root and continues the batch. Host fixture passed; the
  current 1,031-unit cut has 0 such edges among 3,881 native candidates.
  Raw `results/u-unavailable-import-20261005/`.
- Unified extraction now optionally consumes the C++ authority report and
  emits C++ field load tables. A two-root raw-hook build yielded 1 object;
  denied root closure work fell 35,004 to 1,174 definitions. Raw:
  `results/u-authorized-unified-20261005/round-short/`.
- Indirect declarations now enter C++ import resolution; a three-root image
  check found 51 candidates versus 2, with 1/3 built in both versions. Raw:
  `results/u-indirect-authority-20261005/`.
- A pinned C++ recipe builds splitter and authority together. Full recorded
  cut: 1,507 raw-hook imports, zero registrations, 423/160 field rows/programs.
  A three-root paired build matched 51 candidates and 1/3 objects. Raw:
  `results/u-authority-paired-20261005/`.
- Full unified checkpoint is 776 built, with admitted/composed unmeasured;
  historical exact-image cut is 891/224. Next: install generated registration
  in the matching kernel image and measure the full direct-entry KVM round.
