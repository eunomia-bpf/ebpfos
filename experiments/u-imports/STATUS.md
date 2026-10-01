# U status (2026-10-01)

- P's 37 x86-IR codegen objects have 346 live unresolved occurrences,
  175 distinct names, after excluding module-asm metadata and prebound
  `.ksyms` imports. Raw `results/u-imports-p-live-20261001/`.
- Same-build C compile-in: 60 direct provider units from P's saved Clang
  Kbuild commands. Recursive linking defines 324/346 original imports
  (164 names); global DCE removes six more. Sixteen remain external. Raw
  `results/u-imports-live-providers-20261001/` and
  `results/u-imports-auto-20261001/`.
- First expansion exposes machine-asm sites in 32 closures. Ramfs reaches
  `arch_get_unmapped_area{,_topdown}` in a second C expansion, then hits
  eight more asm sites and six-argument ABI codegen. Final: 33 KOperation
  candidate closures, 294 distinct asm forms, four BPF ELFs. Candidate
  table: `P-KOPERATIONS.tsv`; methods and counts: `P-COMPILE-IN.md`.
- Four-vCPU KVM on those four: zero verifier programs. Two fail extern BTF,
  one lacks a typed program section, one has no recognized program. Raw
  `results/u-imports-auto-kvm-20261001/guest.log`. No takeover/execution.
- Transitive frontier includes 138 distinct C state symbols whose writable
  instances lack admitted arena roots. No new donor or compiled-export
  bindings were made. Native wrappers remain a counted transition.
- Next: P supplies generic KOperation lowerings and entry packaging; U
  continues compile-in once those frontiers pass codegen. Arena compat
  supplies isolation, not verification.
