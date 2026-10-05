# U status (2026-10-05)

- C++ cut resolves direct and indirect native imports, source fallbacks and
  verified component providers; C++ BTF authority emits kfunc and M3 scalar
  field tables. Kernel consumes generated syscall and tracing kfunc includes.
- New non-sleeping tracing set: four typed imports across nine cut sites on
  `de109b8a1`. A matching-BTF kernel variant retained one; four-vCPU KVM
  denied ordinary load and admitted the component probe. Raw:
  `results/u-import-audit-20261005/`; details: `TRACING-IMPORTS.md`.
- C++ dead-extern cleanup removed 24/24 metadata-only missing VAR first
  barriers in a paired KVM round, with zero admission gain. Raw:
  `results/u-unused-extern-2-20261005/`; see `UNUSED-EXTERNS.md`.
- C++ cut/dispatch now preserves BTF-less candidate bodies until binding,
  resolves exact image address uses, and gives LTO-renamed statics distinct
  BTF names. In a paired de109 17-root KVM set, 13/13 old missing FUNC BTF
  first failures moved; compiled 13→13, admitted 0→0, composed 0→0. Raw:
  `results/u-function-identity-20261005/`; see `FUNCTION-IDENTITY.md`.
- Current canonical cohort is 1,028 functions on `d93da09c4`; R's prior
  1,016-root cut has 150 compiled / ten admitted. Current composed running
  count is unmeasured. This selected de109 step has no measured full-cohort
  delta. See `experiments/m2-busybox-set/STATUS.md`.
- Next: resolve the current d93 cut's 815 unavailable-import roots, then
  rerun matching-image admission and composed BusyBox execution.
