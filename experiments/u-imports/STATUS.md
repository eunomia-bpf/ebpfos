# U status (2026-10-03)

- Section-convention pass now strips `.smp_locks` and `.discard.*` metadata
  before P's instruction lifter. It preserves executable instructions and
  original form metadata for the KOperation lookup.
- Canonical matching-image 999-function KVM pair: 257→258 BPF objects and
  94→94 stock-verifier admissions. `down_read_trylock` compiles but fails
  pointer-type checking at load. No regressions. Raw:
  `results/u-sections-20261003/canonical/`; summary:
  `SECTION-CONVENTIONS-METADATA.md`.
- The canonical image has `CONFIG_JUMP_LABEL=n` and `CONFIG_BUG=n`.
  Alternatives (1,693 forms), exception tables (926), and static calls
  remain. Next: select alternatives from the four-vCPU guest feature vector
  and record that vector in the build key; then implement exception fixups.
- Synthetic-entry admission is not live execution. Arena compatibility
  provides isolation, not verification.
