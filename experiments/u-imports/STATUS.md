# U status (2026-10-01)

- Input: P's 37 x86-IR codegen objects, 346 live import occurrences and
  175 names. Exact P Clang Kbuild: `results/p-planner-20261001/build/`.
- Same-build C compile-in defines 324/346 original occurrences (164 names);
  DCE removes six, 16 remain external. Retained C functions are emitted as
  global BPF subprograms. Source: `tools/componentizer/imports/`.
- Recursive discovery now continues past independent assembly sites and
  releases old IR each hop. `generic_ro_fops` expanded through qspinlock
  and mutex C, then stopped at five unadmitted native writable globals.
  Raw `results/u-imports-cache-smoke-20261001/`.
- The 37-object state-safe pass stops 30 closures on unadmitted writable
  state, fails codegen for two, and emits five BPF ELFs. Frontier: 4,008
  same-build C function rows still pending compile-in, 909 C state rows,
  14 assembly-symbol rows, 70 generated-operation rows, 33 linker-symbol
  rows, plus 10,294 inline-asm sites. Raw
  `results/u-imports-state-20261001/` and
  `results/u-imports-state-frontier-20261001/`.
- Four-vCPU KVM retried the five ELFs: three missing external BTF, one
  untyped entry, one no recognized program. Zero stock-verifier programs;
  no execution or takeover. Raw
  `results/u-imports-state-kvm-20261001/guest.log`.
- No compiled-component export or native donor call was bound; pending C
  rows are not measured `D_L`. `P-COMPILE-IN.md` has detailed counts.
- Blocked on admitted writable state roots, generic KOperation lowerings
  and typed entry packaging. Unrestricted AIO expansion reached 118 further
  provider units before shared disk headroom stopped the trial. Arena
  compat provides isolation, not verification.
