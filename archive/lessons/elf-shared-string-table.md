# LLVM can share symbol and section strings

The first AOTLINK identity fixture lost the local function name after ELF
serialization. Its calls were still expressed through the same symbol
indices, but the name offsets referred to a rebuilt string table containing
only section names. LLVM had used the same `.strtab` section for both the
symbol strings and `e_shstrndx`.

The ELF linker now retains existing string bytes and offsets when appending
section names. The fixture links a real local call, global data and an
initcall after the move, and the large-section fixture exercises extended
section indices. These are host linker checks, not verifier or KVM evidence.
Raw failed and repaired controls are under `results/aotlink-a2/`.

This is string storage aliasing, distinct from the section identity issue in
[elf-section-name-versus-index.md](elf-section-name-versus-index.md).
The faithful linking and evidence rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md).
