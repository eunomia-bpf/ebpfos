# U status (2026-10-03)

- The pre-P section pass strips `.smp_locks` and `.discard.*` metadata and
  selects single-entry `.altinstructions` from the recorded four-vCPU guest
  feature vector. It preserves whole-form P lookup for equivalent variants.
- Canonical matching-image 999-function KVM pair: metadata pass 258/94,
  alternative selection 260/94 (BPF objects/stock-verifier admissions), with
  no losses. The two new objects fail on unresolved external BTF. Raw:
  `results/u-sections-20261003/canonical-alt/`; summary:
  `SECTION-CONVENTIONS-ALTERNATIVES.md`.
- 815/1,693 alternative sites selected; nested/symbolic/unknown sites remain.
  The image disables `CONFIG_JUMP_LABEL` and `CONFIG_BUG`. Next: coordinate
  `__ex_table` fault branches with P's instruction lifter; validate static
  keys and WARN/BUG on a matching fuller-config image.
- Synthetic-entry admission is not live execution. Arena compatibility
  provides isolation, not verification.
