# U status (2026-10-05)

- C++ cut resolves direct and indirect native imports, source fallbacks and
  admitted component providers. C++ BTF authority emits kfunc and M3 field
  tables; the kernel consumes them through standard per-hook registration.
- Source-backed callbacks remain in the unit through indirect dispatch.
  `special_mapping_fault` moved from denied native `vdso_fault` to the next
  VAR-BTF barrier on the old image; see `INDIRECT-FALLBACK-RETENTION.md`.
- Kernel c775e673d registers the scalar TSC effect for non-sleeping component
  tracing. Paired four-vCPU load: component denied→admitted, ordinary denied
  on both images. Raw: `results/u-tsc-20261005.tar.gz`.
- Final-cut authority now regenerates the C++ registration include after
  fallback/provider binding. Provisional 27 entries became exactly three
  final imported names on the c775 1,009-function cohort. Exact-image BTF
  regenerated the same table; six orchestration tests passed.
- Four-vCPU c775 filtered run: **145 compiled / 22 stock admitted / 19
  running composed**, 6,243 compiled calls, 17 native fallbacks, identical
  native-control output. First permission 0, typed offset 22, distinct-kfunc
  limit 0; 824 roots stop at unavailable imports during extraction. Raw:
  `results/u-c775-final-round-20261005.tar.gz`.
- Previous filtered c775 image: 145/22/18, first permission 0, typed offset
  22, distinct limit 0. Admission set unchanged; one additional bound
  `kernfs_active` execution is workload timing. The new image also includes
  I's native VAR metadata change. Raw:
  `results/u-c775-retain-round-20261005.tar.gz`.
- R broad c775 cut: 747/19/16, 322 first native permissions, 49 typed offsets,
  five distinct-kfunc-limit failures. This uses different cut semantics;
  filtering moves 824 roots to extraction, so 322→0 is not an admission gain.
  See `FINAL-CUT-AUTHORITY.md` and `results/r-unified-c775-20261005.tar.gz`.
- Direct stock feedback produced three compiled-export edges in viable units;
  focused recut preserved 2/3 admissions and unchanged object hashes.
  No native-call or distinct-limit reduction was measured. Raw:
  `results/u-provider-c775-20261005.tar.gz`.
- Next: effect/lifetime contracts for pointer imports (220 mutable-pointer,
  64 pointer-result broad-cut permission cases), then safe provenance for
  embedded-container and variable-offset verifier failures. Do not register
  these from BTF spelling alone or raise verifier limits.
