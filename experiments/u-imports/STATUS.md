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
- Two of three remaining ELFs now have typed `read`/`write` frames from P's
  x86 IR. A four-vCPU KVM guest admitted both `ops_provider` programs on
  the stock verifier (51 instructions each). Original generated section
  was unrecognized by guest libbpf; diagnostic `SEC("syscall")` loaded.
  Raw `results/u-imports-typed-entry-20261002/kvm/guest-syscall.log`.
- `bad_file_open` lacks a published `open` frame adapter. No callback
  execution or native takeover was performed. Details in
  `P-TYPED-ENTRY-ADMISSION.md`.
- Same-build BTF/ELF locates all 788 retained writable-root occurrences:
  592 `.data`, 70 `.rodata`, 69 `.bss`, 56 per-CPU, one ambiguous. The
  29 state stops remain; root location does not prove ownership. Raw
  `results/u-imports-typed-entry-20261002/state-roots.tsv`, details in
  `P-STATE-ROOT-PROVENANCE.md`.
- One-hop same-build C closure compiles `__seq_puts` + `strlen` without
  state/machine operations; reconciled 37-object coverage is 147/346
  original imports, 771 donor edges, 29 state stops, five codegen fails,
  three ELFs. Multi-root bundle and in-cut full-IR selection are verified. Raw
  `results/u-imports-recursive-leaves-37-20261002/coverage-corrected.tsv`;
  details in `P-RECURSIVE-LEAF.md`.
- No compiled export or native donor bound; static edges are not runtime
  `D_L`. Details in `P-MACHINE-ASM-FRONTIER.md`.
- Next: establish writable-root ownership and an `open` frame, then bind
  verified exports. P analyzes machine forms. Arena compat is isolation,
  not verification.
