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
- C++ native prototype fallback preserves outer BTF record layout when a
  deep unrelated pointer graph cannot import. Paired de109 KVM root:
  compiled 1→1, admitted 0→0, composed 0→0; first failure moved from
  incompatible FUNC BTF to the stock verifier's distinct-kfunc limit. Raw:
  `results/u-proto-compat-paired-before-20261005/` and
  `results/u-proto-compat-abi-debug-20261005/`; `PROTOTYPE-RECOVERY.md`.
- C++ definition record recovery replaces compatible forward-only pointer
  parameters with complete matching-image BTF, preserving body debug scopes.
  Paired c58 nine-root KVM: compiled 8→8, admitted 0→0, composed 0→0;
  `shmem_getattr` moves from FWD argument-size failure to typed container
  offset rejection. Raw: `results/u-c58-btf-{before,after,outer}-20261005/`;
  see `DEFINITION-RECORDS.md`.
- Current canonical a306 cohort is 1,020 functions, with no completed matching
  round. Latest completed 5ed round: 730 compiled, 12 admitted, 11 running;
  this selected c58 step does not measure a full-cohort change.
- Next: resolve missing native VAR BTF generically, then the cut's unavailable
  imports without changing stock verifier limits.
