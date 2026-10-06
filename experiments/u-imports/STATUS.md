# U status (2026-10-06)

- Pinned 9acfc86b3 BusyBox cohort: 981 executed functions, Clang/LLVM 18.1.3,
  one per-function native cut. The corrected C++ context pass compiles 756.
- On the original generated-registration image: 21 stock admitted, 19 clean
  composed running; 250 first native-permission, 115 typed-container-offset,
  and 16 distinct-kfunc-limit failures. Raw
  `results/u-tagged-fixed-20261006.tar.gz`.
- Exact-image BTF has 168 generated import IDs; all are valid FUNC prototypes.
  Existing tracing sets total 89 IDs, so adding 168 would exceed the unchanged
  256-entry upstream bound. The 77-entry COMMON set has room. Raw boot trace
  and ID-count diagnosis: `results/u-kfunc-initcall-20261006.tar.gz`.
- The L1 generated set now registers on the stock COMMON hook, with its
  existing filter still requiring a non-sleepable EBPFOS tracing component.
  Reusing the same 756 BPF objects on the rebuilt KVM image gave 21 admitted,
  20 clean composed, 221 first permission failures, 115 container offsets,
  and 16 distinct-kfunc-limit failures. All 29 progressed permission rows
  next fail typed/trusted arguments; no admission gain is claimed. Raw
  `results/u-common-registration-20261006.tar.gz`; details in
  `REGISTRATION-COMMON.md`.
- The 19-to-20 composed variation is not attributed to the registration:
  admitted names are identical, and the original image also ran 20 in an
  earlier guest. No verifier rule or limit changed.
- Next: recover verifier-tracked object provenance at generated wrapper
  arguments, then address typed container offsets without suppressing checks.
