# E1 status (2026-10-01)

- Upstream Linux 7.1.8 from kernel.org; its `fs/pipe.c` is byte identical to pinned `kernel/fs/pipe.c`.
- Real 4-vCPU, 3072 MiB KVM final load: `results/e1-phase2-final2-20261001/guest.log`. All four reduced pipe bodies load on the stock verifier: poll 122, release 264, read 584, write 4159 processed insns.
- Read object: 64 B largest frame, four BPF call frames, 112 B largest summed frames. Write: 88 B, two frames, 88 B. These stack figures are compiled-object estimates; raw disassembly is alongside the guest log.
- Real arena alloc/free and anonymous page release load. Twelve of 18 operation kinds remain diagnostic stubs. Arena refcount decrement requires a real component lock.
- Service probes: `results/e1-phase2-service-probes2-20261001/guest.log` (stack user-copy and map-value lock pass; arena user-copy, user-write, arena lock, and socket signal fail). Syscall write also rejected `bpf_send_signal`.
- Blocker sequence: arena pointer cast → `arg:arena` tags → read 8193-jump complexity / write global arena return. Source outlining and a static helper resolved the last two.
- Verdict: this regex-based feasibility harness is not the componentizer or a semantic pipe implementation. Arena-SFI is isolation, not verification. Stock BPF admits reduced control flow; full compat needs typed L1 effects for lock/wait, copy, wake/poll/fasync, signal, and lifecycle accounting.
- Phase 3: 13 generic L1 effect kfuncs and native scope API in `kernel/kernel/ebpfos/services.c`; base implementation 529 C lines plus 28 header lines, non-KUnit `.text` 3,998 B. Contract in `SERVICES.md`.
- Kernel `7cdde962e` publishes `ebpfos_effect_kfunc_allowed(u32)` in `include/linux/ebpfos_services.h` for R's provider allowlist. Production and KUnit objects compile: `results/e1-service-allowlist-20261001/{build,kunit-object-final}.log`; new membership assertion awaits KVM.
- Effects-mode read/write entries now match the canonical 304-byte call frame and compile; four baseline loads still pass in stock KVM: `results/e1-canonical-frame-stock-20261001/guest.log`.
- Guest loader supports `E1_COMPONENT=1` admitted-load probes using the existing L1 test policy; host loader and activator compile, guest admission has not run yet.
- Real KVM service KUnit: `results/e1-services-kvm-20261001/kunit-guest/guest.log`, 2 pass/0 fail. E1 effects-mode objects compile but ordinary BPF loading is correctly denied by component admission filter.
- R has a live iterator scope route change in progress in the shared checkout; E1 still lacks a canonical-frame provider with persistent arena pipe state. D's host differential adapter exists, but no E1 guest adapter or pipe differential result yet.
- Next: boot the new KUnit image, verify R's allowlist admission, then build persistent arena state and run D's Linux-vs-compat trace in KVM.
