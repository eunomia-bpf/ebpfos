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
  `SECTION-CONVENTIONS-EXCEPTION-ALTERNATIVES.md`, and
  `SECTION-CONVENTIONS-GUEST-FEATURES.md`.
- 1,089/1,693 alternative sites have concrete instruction selection; 450/570
  auxiliary feature branches had known bits in the old vector. The matching
  guest capture now records all 768 kernel capability and bug bits, including
  previously unknown FSRS=0.
- Conditional fault-load fallback: 261/999 BPF and 94/999 stock verifier
  before and after in exact-image four-vCPU KVM. Raw:
  `results/u-sections-20261003/canonical-conditional/`; summary:
  `SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md`.
- On the new pinned 1,031-function cohort, closure compiled/admitted 265/95;
  the per-function native cut compiled/admitted 855/140 in exact-image
  four-vCPU KVM (+590/+45). The cut emits 3,428 static native callsites in
  compiled objects, 266 in admitted objects; per-root data:
  `results/u-closure-20261004/canonical-cut/native-call-sites.tsv`.
  The stock verifier rejects ordinary BTF-visible functions as unregistered
  kfuncs (324 cut cases). Summary: `CLOSURE-CUT.md`.
- Next: resolve native import eligibility and compiled-export composition;
  then lower remaining exception-table classes with P. Runtime D_L needs
  composed execution.
- Synthetic-entry admission is not live execution. Arena compatibility
  provides isolation, not verification.
