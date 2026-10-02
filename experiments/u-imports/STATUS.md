# U status (2026-10-02)

- Input: P's 37 x86-IR codegen objects, 346 live import occurrences;
  exact P Clang 18.1.3 Kbuild at `results/p-planner-20261001/build/`.
- C providers follow Kbuild's vmlinux and five linked modules, with
  strong-over-weak selection. Scoped transitive compile-in defines
  141/346 original imports, including three `efivarfs` module callees.
- Native registration module assembly now leaves emitted BPF IR;
  executable `.static_call.text` stays as a KOperation boundary. Inode
  ELF undefined symbols fall 79→4; tracefs falls 2→0. Raw
  `results/u-imports-registration-37-20261002/`.
- Frontier at the root-directory + `lib/` + `kernel/locking/` cut:
  799 unbound cross-subsystem C edges, 179 generated-operation rows,
  5,101 inline-asm sites, 398 C-state rows, nine `jiffies` linker rows.
  Twenty-six objects stop on unadmitted writable state, five fail
  codegen, six emit BPF ELFs.
- Four-vCPU KVM retried all six ELFs: three missing external BTF, one
  untyped entry, two map-only loads without recognized programs. Zero
  stock-verifier programs, execution, or takeover. Raw
  `results/u-imports-registration-kvm-20261002/guest.log`.
- No compiled export or native donor bound; static edges are not runtime
  `D_L`. Details in `P-REGISTRATION-ASM.md`.
- Next: bind verified component exports, admit owned writable roots,
  lower retained machine operations, and supply typed program entries.
  Arena compat supplies isolation, not verification.
