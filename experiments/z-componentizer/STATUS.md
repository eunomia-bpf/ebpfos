# Z status (2026-10-01)

- Target: unmodified pinned `fs/eventfd.c` first; pipe follows. Arena compat is isolation, not verification.
- Arch front end: 50 generic and 18 local headers; BPF-target generated headers; normal x86 Kbuild and BPF arch both run the LLVM pass. Raw: `results/z-eventfd-kbuild-20261001/`, `results/z-eventfd-arch-final-20261001/`.
- E2: `eventfd_ctx`, 25 exact crossings, two families. Five owned scalar-field accesses now use arena AS1, rooted by handle→offset map; IR verifies and BPF backend emits ELF: `results/z-file-flags-20261001/`.
- Imports lowered: bounded user copy, `_copy_to_iter`, both E2 `file.f_flags` loads. Kernel services `e0a0c8728`, `0f137cdfc`; IRQ-safe per-kind counter transaction `24d7e24f6` builds and its KUnit scope test passes in four-vCPU KVM (`results/z-irq-e1-kvm-20261001/guest.log`).
- Stock Linux 7.1.8, four-vCPU KVM: root map create/lookup, AS1 write/read, remove execute (`results/z-arena-root-kvm-20261001/guest8/guest.log`: load 0, run 0/retval 0).
- Pinned L1, four-vCPU KVM: extended BTF-generated route attached to live eventfd; Linux fallback write/poll/read and routed close pass (`results/z-route-kvm-20261001/guest2/guest.log`). No component takeover.
- Full generated eventfd ELF: `results/z-eventfd-full-open-20261001/guest.log` records libbpf `OPEN_FAIL -95` on `.spinlock.text` before verifier; no BPF entry yet.
- Generic LLVM CFG spin audit runs through Clang `-fpass-plugin` and identifies both wait calls inside read/write locks; strict mode rejects them (`results/z-spin-clang-20261001/`, `results/z-spin-audit-20261001/`). No spin section has been outlined yet.
- Typed audit of the full arena build finds `eventfd_ctx.count` AS1 reads/writes inside source locks plus unresolved wake/task effects (`results/z-spin-full-20261001/spin-regions.tsv`). E1's scalar transaction is pinned at kernel `716cc3f15`; lowering must migrate count to the kernel slot and retry source decisions on mismatch.
- Remaining: automatically outline IRQ lock/wait/wake critical sections into safe transactions; lower task/lifetime imports; generate entry and migration (count/flags and native retirement), then admit and compare traces. Manual inputs: four entry names, E2 tables, `file.private_data` anchor.
