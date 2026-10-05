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
- Current canonical cohort is 992 functions on `4a73cdb32`. Compatibility
  reload has 756 compiled / seven admitted for 986 completed roots; no
  matching-image admission or composed execution yet. This step changes no
  canonical compiled/admitted count. See `experiments/m2-busybox-set/STATUS.md`.
- Next: R's matching-image round must generate the tracing include from that
  image, use the resulting kernel build, then measure stock admissions and
  the composed BusyBox running count. Missing native VAR BTF (310 projected
  roots) remains the largest import-side first barrier.
