# U status (2026-10-01)

- Input: P's 37 x86-IR codegen objects, 346 live import occurrences and
  175 names. Exact P Clang Kbuild: `results/p-planner-20261001/build/`.
- Same-build C compile-in defines 324/346 original occurrences (164 names);
  DCE removes six, 16 remain external. Retained C functions are emitted as
  global BPF subprograms. Source: `tools/componentizer/imports/`.
- Provider C is sliced by imported function roots with LLVM global DCE;
  referenced state and constants remain defined. A former `llvm-extract`
  trial omitted these globals and is marked invalid in its raw directories.
- `generic_ro_fops` recursively expanded through qspinlock and mutex C,
  then stopped at the live `qnodes` writable global. Raw
  `results/u-imports-closure-readwrite-20261001/`.
- The valid 37-object pass stops 30 closures on unadmitted writable state,
  fails codegen for two, and emits five BPF ELFs. Frontier: 3,727 pending
  same-build C function rows, 761 C state rows, 12 assembly-symbol rows,
  73 generated-operation rows, 29 linker-symbol rows, plus 6,946 asm sites.
  Raw `results/u-imports-closure-37-20261001/` and
  `results/u-imports-closure-37-frontier-20261001/`.
- Four-vCPU KVM retried five ELFs: three missing external BTF, one untyped
  entry, one no recognized program. Zero stock-verifier programs and no
  execution or takeover. Raw
  `results/u-imports-closure-37-kvm-20261001/guest.log`.
- No compiled-component export or native donor call was bound; pending C
  rows are not measured `D_L`. `P-COMPILE-IN.md` has detailed counts.
- Next: finish corrected AIO transitive expansion, then retry newly emitted
  objects. Remaining blockers are admitted writable state roots, generic
  KOperation lowerings and typed entry packaging. Arena compat provides
  isolation, not verification.
