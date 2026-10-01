# Z status (2026-10-01)

- First target: unmodified pinned `fs/eventfd.c`; pipe follows.
- Works: BPF arch front end plus LLVM plugin emits verified eventfd IR and a diagnostic eBPF ELF for the read/write/poll/release closure, with no source regex or per-function shim.
- Raw: `results/z-eventfd-20261001/` and `results/z-eventfd-arch-final-20261001/`; 50 reused generic and 18 local arch headers across eventfd and generated-header builds. BPF bounds, scheduler offset, and time constants are generated from pinned sources with no x86 generated headers.
- E2 boundary: `eventfd_ctx`, 25 exact crossings, two families. IR inventory: 49 owned GEPs, 18 foreign candidates, 13 sync candidates, seven allocation candidates.
- KVM: `results/z-eventfd-kvm-20261001/guest.log`, real Linux 7.1.8, four vCPUs; libbpf `OPEN_FAIL -2` on `_copy_from_user` BTF before verifier. No load or execution claim.
- Next: arena address-space rewrite and stable object handle; kernel-side L1 lock/wait state; typed file/task/copy imports; loop and entry lowering; stock-verifier load. Arena compat gives isolation, not verification.
