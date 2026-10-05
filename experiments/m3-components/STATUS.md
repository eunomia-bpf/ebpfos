# M3 C++ component toolchain port (2026-10-05)

- Coordinator c2f61029/bf36c005 removes product Python generators. No M3
  in-progress edits depended on them; prior route fixes are historical.
- New libbpf/LLVM C++ BTF model reads raw BTF/ELF directly. The compiled
  type-version tool reproduces all 3,357 canonical named layouts exactly,
  including anonymous typedefs, bitfields and canonical callable types.
- C++ field publisher reproduces `field-ownership.tsv` byte for byte:
  9,708 rows; 6,444 single-source candidates, 2,390 ambiguous, 874 no-writer.
  Ambiguity: 1,862 writer sources, 291 source types, four overlaps,
  233 unresolved fields. No ambiguous row selects an owner.
- Real Clang BTF fixtures pass: add-field versions, bit widths, aliases,
  typed interfaces, overlaps, unknown/shared writers and version mismatches.
  Candidate ownership does not prove aliases, exclusivity, lifetime or locks.
- Raw `results/m3-cpp-port-20261005/`; tools `.build/m3-cpp-port/`.
  No bpftool JSON subprocess or source/IR regex in the C++ product path.
- Existing manifest is retained evidence from the retired generator:
  1,605 candidates (1,113 single-source; 482 shared), 1,001 assigned tables,
  999 typed, 17,083 typed imports plus 213 unresolved; median two members,
  max 769; 584/1,031 BusyBox assigned. Counts and all versions unchanged.
- LLVM migration pass emits code as IR; headers contain BTF data only.
  Native tests cover copies, additions, overlap/bounds and schema rejection.
- Four-vCPU KVM: `results/m3-cpp-migration-20261005/kvm/`; sixteen live
  buffers migrate, epochs 1/2/3 publish/rollback; fault after eight entries
  and normal rollback each restore 14 native bytes; guest status zero.
- Next: finish checking C++ whole E2/P join. Report rendering stays Python.
  Retired Python generators are not restored or invoked.
- Prior upgrade evidence: `results/m3-bulk-ownership-20261004/kvm/`.
  Sixteen exported pipe buffers migrate; rollback/fault restore 14 native bytes.
  Diagnostic accessors, original methods native; arena isolation is not
  verification. Unified BusyBox running gain remains zero.
