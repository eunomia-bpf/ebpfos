# U status (2026-10-05)

- C++ cut resolves direct and indirect native imports, source fallbacks and
  verified component providers; C++ BTF authority emits kfunc and M3 scalar
  field tables. Kernel consumes generated syscall and tracing kfunc includes.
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
- Tracing L1 non-sleeping effects and C++ cut authority now feed the native
  image's standard kfunc sets. Paired four-vCPU load probes admit both an
  existing L1 effect and a generated scalar import only as components.
  Raw: `results/u-tracing-{nonsleep,generated}-20261005/`;
  see `TRACING-CUT-AUTHORITY.md` for the 216-row audit.
- Matching-source 12cafe KVM: 145/1,004 compiled, 22 admitted/substituted,
  18 clean running, 6,177 compiled calls. Permission first barriers 3;
  unavailable imports at extraction 824; typed container offsets 21. Raw:
  `results/u-12cafe-native-20261005/`. The 5ed 730/12/11 and 216 permission
  rows use different source/runtime inputs, so their delta is not paired.
- Kernel c775e673d moves the scalar TSC effect to the non-sleeping component
  set. Paired four-vCPU KVM load: component denied→admitted, ordinary denied
  on both images. Raw: `results/u-tsc-20261005.tar.gz`.
- Next: measure the current generated-registration unified round, feed stock
  admissions back as compiled providers, then address typed container offsets.
