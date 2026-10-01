# Z status (2026-10-01)

- Works: LLVM 18.1.3 plugin runs inside normal Kbuild on unmodified pinned `fs/pipe.c`; typed IR inventory records 210 owned GEPs and 89 core-object candidates.
- Raw evidence: `results/z-componentizer-20261001/` (`kbuild-pipe.log`, `pipe-inventory.tsv`, `pipe.ll`, BPF target and `llc` failure logs).
- Blocker: x86 Kbuild flags and headers reject direct BPF compilation; forcing the x86 word-size macro exposes unsupported x86 asm constraints. x86 IR has architecture assembly and `llc -march=bpf` crashes at `pipe_lock`.
- Oracle: no arena rewrite, handle imports, BPF object, or KVM admission yet. E1's stubbed loads are not this outcome; arena-SFI is isolation, not verification.
- Next: make an architecture-neutral Kbuild IR path, then trace allocation and stable-handle origins before rewriting pointers or generating typed imports.
