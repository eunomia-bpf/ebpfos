# Whole-kernel baseline, 2026-10-01

- Pinned source archive and upstream Clang full-LTO build are in `/tmp/ebpfos-m2-lto-20261001/`; original gitlink `596e8f0f5`. The LTO link is running. No global execution count yet.
- Splitter inventories definitions and clones same-IR direct-call closures. A small dummy IR test emitted 2/2 units and verified their LLVM IR.
- Function driver snapshots committed F/P/U/arena LLVM passes. Smoke diagnostic on two dummy init/exit closures: 0/2 BPF codegen (unmapped x86 inline asm); on two simple dummy methods: 2/2 BPF codegen. These are host diagnostics, not KVM verifier results.
- Next: finish the pinned LTO image and linked IR, run the complete census, load emitted objects in a real four-vCPU KVM guest, and commit the global table.
