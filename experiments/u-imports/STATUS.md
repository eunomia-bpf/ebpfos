# U status (2026-10-02)

- Input: P's 37 x86-IR codegen objects, 346 live import occurrences;
  exact P Clang 18.1.3 Kbuild at `results/p-planner-20261001/build/`.
- Linked C and closed leaves define 145/346 original imports; 12 out-of-cut
  functions remove 30 static donor edges (799→769). Raw
  `results/u-imports-closed-leaves-strict-37-20261002/`.
- Executable module assembly now retains 240 C-root occurrences, 48
  distinct targets, across ten components. It exposes inode's eight
  unadmitted tracepoint/static-call globals. Raw
  `results/u-imports-machine-c-37-20261002/`.
- Guest-guided same-build C retry defines `single_open` and
  `mm_get_unmapped_area`: 147/346 original imports, 772 exposed unbound C
  edges, 5,103 inline-asm sites. Two more objects stop on state, giving
  29 state stops, five codegen failures, three BPF ELFs. Raw
  `results/u-imports-guest-c-37-20261002/`.
- Three of 37 objects now have diagnostic stock-verifier admissions in
  four-vCPU KVM: two typed read/write entries (51 instructions each) and
  the unchanged, pointer-unused `bad_file_open` body (7 instructions).
  The latter's BTF failed optional load; no native `open` frame exists.
  No callback execution or takeover. Raw
  `results/u-imports-unused-entry-20261002/guest.log`; details in
  `P-TYPED-ENTRY-ADMISSION.md` and `P-UNUSED-ENTRY-ADMISSION.md`.
- Same-build BTF/ELF locates all 788 retained writable-root occurrences:
  592 `.data`, 70 `.rodata`, 69 `.bss`, 56 per-CPU, one ambiguous. The
  29 state stops remain; root location does not prove ownership. Raw
  `results/u-imports-typed-entry-20261002/state-roots.tsv`, details in
  `P-STATE-ROOT-PROVENANCE.md`.
- Direct C bundles, including two with counted donor frontiers, give
  reconciled 37-object coverage of 149/346 original imports, 770 static
  donor edges, 29 state stops, five codegen fails, and three ELFs. Raw
  `results/u-imports-donor-c-20261002/coverage-reconciled.tsv`;
  details in `P-RECURSIVE-LEAF.md`.
- BusyBox refocus: 1,071/1,077 saved executed names join the matching IR;
  109 BPF and 22 stock-verifier admissions in real four-vCPU KVM. Its 186
  unresolved direct calls end at assembly, none at same-build C. Raw
  `results/u-busybox-compilein-20261002/`; details in `BUSYBOX-COMPILE-IN.md`.
- Import follow-up: ten first missing-BTF cases = 1 assembly, 2 native scalars,
  6 native table addresses, 1 callback store; zero alias calls. Raw `results/u-busybox-import-frontier-20261002/`.
- Next U compile-in awaits a C donor edge; P owns assembly KOperations. No runtime `D_L` reduction. Arena compat is isolation, not verification.
