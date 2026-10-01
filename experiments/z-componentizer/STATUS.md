# Z status (2026-10-01)

- Works: LLVM 18.1.3 plugin runs inside normal Kbuild on unmodified pinned `fs/pipe.c`; typed IR inventory records 210 owned GEPs and 89 core-object candidates.
- Package pass also ran inside normal pinned-kernel Kbuild (`results/z-kbuild-package-20261001/build.log`): `fs/pipe.o` built, 12 retained definitions under x86 config.
- Raw evidence: `results/z-componentizer-20261001/` (`kbuild-pipe.log`, `pipe-inventory.tsv`, `pipe.ll`, BPF target and `llc` failure logs).
- Blocker: x86 Kbuild flags and headers reject direct BPF compilation; forcing the x86 word-size macro exposes unsupported x86 asm constraints. x86 IR has architecture assembly and `llc -march=bpf` crashes at `pipe_lock`.
- Oracle: no arena rewrite, handle imports, loadable component, or verifier admission yet. E1's stubbed loads are not this outcome; arena-SFI is isolation, not verification.
- Next: regenerate BPF arch-specific headers, trace allocation and stable-handle origins, then rewrite owned pointers and foreign imports.
- BPF arch progress: `tools/componentizer/arch/ebpf/compile.py` builds unmodified pipe to BPF-target IR with the plugin; `opt -passes=verify` passes. Raw: `results/z-arch-20261001/`.
- Arch size: 49 reused generic headers, 17 local overrides (311 lines), six config choices; three generated headers are still borrowed from E2's x86 build. Full list: `arch-headers.txt`.
- Whole-TU BPF CPU v3 object build fails on three `memcpy` sites in `pipe_resize_ring`. Package pass selects ten functions plus anonymous buffer-ops table and emits an eBPF ELF from unchanged source: `results/z-package-clean-20261001/`.
- That ELF has no program entry section or KVM admission and has 22 distinct unresolved external calls. Core pointer, lock-handle, migration, and import lowering remain missing.
- Package pass reports 52 external and 11 indirect IR call sites (`results/z-package-clean-20261001/pipe-package.tsv`), including buffer ops and poll dispatch that require typed imports.
- Real 4-vCPU KVM diagnostic: `results/z-kvm-20261001T084625Z/guest.log`, upstream 7.1.8. libbpf `OPEN_FAIL -2` on unresolved `free_uid` BTF before verifier; no admission claim.
- IR layout reports: `results/z-layout-{x86,bpf}-20261001/`: owned pipe struct 144→168 B, pipe buffer 40→40 B; foreign file 160→168 B, inode 496→528 B. Migration must be field-aware; foreign fields need imports.
- SMP barriers now emit unresolved `ebpfos_arch_mb` import; LLVM 18 BPF cannot select `__atomic_thread_fence` (`results/z-arch-20261001/fence.log`). This preserves the ordering requirement as an explicit L1 dependency.
