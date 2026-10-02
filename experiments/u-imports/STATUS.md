# U status (2026-10-02)

- Input: P's 37 x86-IR codegen objects, 346 live import occurrences;
  exact P Clang 18.1.3 Kbuild at `results/p-planner-20261001/build/`.
- Kbuild-linked vmlinux/module C providers plus automatic closed C leaves
  define 145/346 original imports (was 141). Twelve out-of-cut C
  functions remove 30 static donor edges (799 to 769). Raw
  `results/u-imports-closed-leaves-strict-20261002/` and
  `results/u-imports-closed-leaves-strict-37-20261002/`.
- Aggregate `module-assembly.tsv`: 240 executable `.static_call.text`
  candidate sites, 48 exact forms, ten components. Seventy-three have a
  direct non-module IR reference; 167 do not. This is not a reachability
  proof. Raw `results/u-imports-machine-ir-ref-37-20261002/`.
- At the root-directory + `lib/` + `kernel/locking/` cut: 769 unbound
  cross-subsystem C edges, 179 generated-operation rows, 5,101 inline-asm
  sites, 398 C-state rows. Twenty-six objects stop on unadmitted state,
  five fail codegen, six emit BPF ELFs.
- Fresh four-vCPU KVM tried all six current ELFs: three missing external
  BTF, one untyped entry, two map-only loads without a recognized program.
  Zero stock-verifier programs, execution, or takeover. Raw
  `results/u-imports-closed-leaves-strict-kvm-20261002/guest.log`.
- No compiled export or native donor bound; static edges are not runtime
  `D_L`. Details in `P-MACHINE-ASM-FRONTIER.md`.
- Next: admit writable roots and typed entries, then bind verified exports;
  P analyzes the directly referenced machine forms. Arena compat supplies
  isolation, not verification. Details in `P-CLOSED-LEAF-COMPILE-IN.md`.
