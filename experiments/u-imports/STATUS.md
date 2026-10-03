# U status (2026-10-03)

- The pre-P section pass strips `.smp_locks` and `.discard.*`, selects
  single-entry alternatives from the four-vCPU feature vector, and lowers
  single-entry `EX_TYPE_UACCESS` scalar loads to stock nofault helpers with
  the recorded fixup branch.
- Canonical matching-image 999-function KVM sequence: metadata 258/94,
  alternatives 260/94, exception scalar loads 260/94 (BPF objects/stock
  verifier). Five roots exercised four exception rewrites each. Raw:
  `results/u-sections-20261003/canonical-ex4/`; summaries:
  `SECTION-CONVENTIONS-ALTERNATIVES.md` and
  `SECTION-CONVENTIONS-EXCEPTION.md`.
- 815/1,693 alternative sites selected; nested/symbolic/unknown sites remain.
  Next: prioritize remaining section forms on the BusyBox pipe-write slice,
  then fault-tolerant stores and other extable types with P. The image disables
  `CONFIG_JUMP_LABEL` and `CONFIG_BUG`.
- Synthetic-entry admission is not live execution. Arena compatibility
  provides isolation, not verification.
