# U status (2026-10-02)

- Input: P's 37 x86-IR codegen objects, 346 live import occurrences;
  exact P Clang 18.1.3 Kbuild at `results/p-planner-20261001/build/`.
- Provider lookup follows `vmlinux.a`, Kbuild's five `modules.order`
  modules and their `.mod` leaf members, with strong-over-weak selection.
  Host-tool and unlinked objects stay excluded.
- At the root-directory + `lib/` + `kernel/locking/` source cut,
  transitive C compile-in defines 141/346 original imports. The three
  new resolutions are `efivarfs` callees in its `vars.o` module member.
- Frontier: 799 unbound cross-subsystem C edges, 179 generated-operation
  rows, 5,101 inline-asm sites, 398 C-state rows, nine `jiffies` linker
  symbol rows. Twenty-six objects stop on unadmitted writable state,
  five fail codegen, six emit BPF ELFs. `efivarfs` reaches `osq_node` and
  `qnodes` unadmitted globals. Raw
  `results/u-imports-linked-modules-37-20261002/`.
- Four-vCPU KVM retried all six ELFs: four missing external BTF, one
  untyped entry, one no recognized program. Zero stock-verifier programs,
  execution, or takeover. Raw
  `results/u-imports-linked-modules-kvm-20261002/guest.log`.
- No compiled export or native donor bound; static edges are not runtime
  `D_L`. Details in `P-MODULE-COMPILE-IN.md`.
- Next: consume verified component exports, admitted writable state roots,
  generic KOperation lowerings and typed entry packaging as they land.
  Arena compat supplies isolation, not verification.
