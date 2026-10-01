# U status (2026-10-01)

- Input: P's 37 x86-IR codegen objects, 346 live import occurrences;
  exact P Clang 18.1.3 Kbuild at `results/p-planner-20261001/build/`.
- Provider lookup now follows Kbuild's `vmlinux.a` link members and
  strong-over-weak definition selection. This excludes host tools and
  built-but-unlinked objects without import-specific annotations.
- At the root-directory + `lib/` + `kernel/locking/` cut, transitive
  same-build C compile-in defines 138/346 original imports. Linked C
  providers retain referenced constants and state; surviving functions
  are global BPF subprograms.
- Frontier: 794 unbound cross-subsystem C edges, 179 generated-operation
  rows, 5,101 inline-asm sites, 398 C-state rows, 12 rows without a linked
  definition. Twenty-six objects stop on unadmitted writable state, five
  fail codegen, six emit BPF ELFs. Raw
  `results/u-imports-linked-rootdir-37-20261001/`.
- Four-vCPU KVM retried all six ELFs: four missing external BTF, one
  untyped entry, one no recognized program. Zero stock-verifier programs,
  execution, or takeover. Raw
  `results/u-imports-linked-rootdir-kvm-20261001/guest.log`.
- No compiled export or native donor bound; static edge counts are not
  runtime `D_L`. Details in `P-LINKED-COMPILE-IN.md`.
- Next: consume verified component exports, admitted writable state roots,
  generic KOperation lowerings and typed entry packaging as they land.
  Arena compat supplies isolation, not verification.
