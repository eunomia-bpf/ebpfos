# U status (2026-10-04)

- The pre-P section pass strips `.smp_locks` and `.discard.*`, selects
  single-, two-entry, exception-spanning, and known auxiliary alternatives
  from the four-vCPU feature vector, and
  lowers single-entry `EX_TYPE_UACCESS` scalar loads to sequential stock
  nofault helpers with the recorded fixup branch.
- Canonical matching-image 999-function KVM sequence: metadata 258/94,
  alternatives 260/94, exception scalar loads 260/94, nested alternatives
  257/94, auxiliary alternatives 259/94, exception-spanning alternatives
  260/94, full guest feature vector 261/94 (BPF objects/stock verifier).
  The last +1 aggregate compile gain had zero inline-asm sites; causal gain
  was 0/0. Raw: `results/u-sections-20261003/canonical-fullfeatures/`;
  summaries:
  `SECTION-CONVENTIONS-ALTERNATIVES.md`, `SECTION-CONVENTIONS-EXCEPTION.md`,
  `SECTION-CONVENTIONS-NESTED-ALTERNATIVES.md`, and
  `SECTION-CONVENTIONS-AUX-ALTERNATIVES.md`, and
  `SECTION-CONVENTIONS-EXCEPTION-ALTERNATIVES.md` and
  `SECTION-CONVENTIONS-GUEST-FEATURES.md`.
- 1,089/1,693 alternative sites have concrete instruction selection; 450/570
  auxiliary feature branches had known bits in the old vector. The matching
  guest capture now records all 768 kernel capability and bug bits, including
  previously unknown FSRS=0.
- Conditional fault-load fallback: 261/999 BPF and 94/999 stock verifier
  before and after in exact-image four-vCPU KVM. Raw:
  `results/u-sections-20261003/canonical-conditional/`; summary:
  `SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md`.
- On the pinned 1,031-function cohort, ordinary closure is 265/95 on first
  pass (265/101 with M2 retry); the per-function native cut is 855/140.
  Binding admitted providers and selecting a passing object per root yields
  866/160 after provider binding; fixed-point propagation gives 867/167
  (+12/+27 versus the cut). Raw four-vCPU KVM and selected per-root counts:
  `results/u-closure-20261004/` (`canonical-cut`, `canonical-provider`,
  `canonical-provider-round3`, `canonical-provider-round4`,
  `canonical-provider-round5`, `selected-round5`). Summary:
  `CLOSURE-PROVIDERS.md`. Static provider composition re-verifies
  the combined body; it is not cross-program dispatch. Runtime D_L still
  needs composed execution and the native-call counter.
- Next: resume exception-table classes with P; runtime D_L needs composed execution.
- Synthetic-entry admission is not live execution; arena isolation is not verification.
