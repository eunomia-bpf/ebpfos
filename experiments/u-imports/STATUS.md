# U status (2026-10-03)

- The pre-P section pass strips `.smp_locks` and `.discard.*`, selects
  single-, two-entry, and known auxiliary alternatives from the four-vCPU
  feature vector, and
  lowers single-entry `EX_TYPE_UACCESS` scalar loads to stock nofault helpers
  with the recorded fixup branch.
- Canonical matching-image 999-function KVM sequence: metadata 258/94,
  alternatives 260/94, exception scalar loads 260/94, nested alternatives
  257/94, auxiliary alternatives 259/94 (BPF objects/stock verifier). The
  auxiliary rule caused 0 compiled and 0 verifier gains in affected roots;
  the two aggregate compiled gains have no auxiliary form. Raw:
  `results/u-sections-20261003/canonical-aux/`; summaries:
  `SECTION-CONVENTIONS-ALTERNATIVES.md`, `SECTION-CONVENTIONS-EXCEPTION.md`,
  `SECTION-CONVENTIONS-NESTED-ALTERNATIVES.md`, and
  `SECTION-CONVENTIONS-AUX-ALTERNATIVES.md`.
- 858/1,693 alternative sites have concrete instruction selection; 450/570
  auxiliary feature branches have known bits. Exception-sharing sites and
  unknown bits remain. Next: fault-tolerant stores and other extable types
  with P, prioritizing the BusyBox pipe-write slice. The image disables
  `CONFIG_JUMP_LABEL` and `CONFIG_BUG`.
- Synthetic-entry admission is not live execution. Arena compatibility
  provides isolation, not verification.
