# U status (2026-10-03)

- The pre-P section pass strips `.smp_locks` and `.discard.*`, selects
  single- and two-entry alternatives from the four-vCPU feature vector, and
  lowers single-entry `EX_TYPE_UACCESS` scalar loads to stock nofault helpers
  with the recorded fixup branch.
- Canonical matching-image 999-function KVM sequence: metadata 258/94,
  alternatives 260/94, exception scalar loads 260/94, nested alternatives
  257/94 (BPF objects/stock verifier). The last run's three compile losses
  have no nested alternative form. Raw:
  `results/u-sections-20261003/canonical-nested/`; summaries:
  `SECTION-CONVENTIONS-ALTERNATIVES.md`, `SECTION-CONVENTIONS-EXCEPTION.md`,
  and `SECTION-CONVENTIONS-NESTED-ALTERNATIVES.md`.
- 858/1,693 alternative sites selected; symbolic/auxiliary and
  exception-sharing sites remain.
  Next: prioritize remaining section forms on the BusyBox pipe-write slice,
  then fault-tolerant stores and other extable types with P. The image disables
  `CONFIG_JUMP_LABEL` and `CONFIG_BUG`.
- Synthetic-entry admission is not live execution. Arena compatibility
  provides isolation, not verification.
