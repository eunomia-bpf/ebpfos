# U status (2026-10-02)

- Input: P's 37 x86-IR codegen objects, 346 live import occurrences;
  exact P Clang 18.1.3 Kbuild at `results/p-planner-20261001/build/`.
- Kbuild-linked vmlinux and module C providers give 141/346 scoped
  transitive compile-ins. Native registration assembly is removed from
  emitted BPF; executable machine assembly is retained.
- New aggregate `module-assembly.tsv`: 240 executable `.static_call.text`
  candidate sites, 48 exact forms, ten components. These are unlowered
  KOperation candidates for P. Raw
  `results/u-imports-machine-frontier-37-20261002/`.
- At the root-directory + `lib/` + `kernel/locking/` cut: 799 unbound
  cross-subsystem C edges, 179 generated-operation rows, 5,101 inline-asm
  sites, 398 C-state rows. Twenty-six objects stop on unadmitted state,
  five fail codegen, six emit BPF ELFs.
- Fresh four-vCPU KVM tried all six current ELFs: three missing external
  BTF, one untyped entry, two map-only loads without a recognized program.
  Zero stock-verifier programs, execution, or takeover. Raw
  `results/u-imports-machine-frontier-kvm-20261002/guest.log`.
- No compiled export or native donor bound; static edges are not runtime
  `D_L`. Details in `P-MACHINE-ASM-FRONTIER.md`.
- Next: consume verified component exports and admitted writable roots;
  P supplies machine-operation semantics, and typed entry packaging is
  needed for verifier admission. Arena compat supplies isolation, not
  verification.
