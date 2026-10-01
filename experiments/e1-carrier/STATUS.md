# E1 status (2026-10-01)

- Upstream Linux 7.1.8 from kernel.org; its `fs/pipe.c` is byte identical to pinned `kernel/fs/pipe.c`.
- Real 4-vCPU, 3072 MiB KVM final load: `results/e1-phase2-final2-20261001/guest.log`. All four reduced pipe bodies load on the stock verifier: poll 122, release 264, read 584, write 4159 processed insns.
- Read object: 64 B largest frame, four BPF call frames, 112 B largest summed frames. Write: 88 B, two frames, 88 B. These stack figures are compiled-object estimates; raw disassembly is alongside the guest log.
- Real arena alloc/free and anonymous page release load. Twelve of 18 operation kinds remain diagnostic stubs. Arena refcount decrement requires a real component lock.
- Service probes: `results/e1-phase2-service-probes2-20261001/guest.log` (stack user-copy and map-value lock pass; arena user-copy, user-write, arena lock, and socket signal fail). Syscall write also rejected `bpf_send_signal`.
- Blocker sequence: arena pointer cast → `arg:arena` tags → read 8193-jump complexity / write global arena return. Source outlining and a static helper resolved the last two.
- Verdict: this regex-based feasibility harness is not the componentizer or a semantic pipe implementation. Arena-SFI is isolation, not verification. Stock BPF admits reduced control flow; full compat needs typed L1 effects for lock/wait, copy, wake/poll/fasync, signal, and lifecycle accounting.
- Phase 3: 13 generic L1 effect kfuncs and native scope API in `kernel/kernel/ebpfos/services.c`; base implementation 529 C lines plus 28 header lines, non-KUnit `.text` 3,998 B. Contract in `SERVICES.md`.
- Kernel `7cdde962e` publishes `ebpfos_effect_kfunc_allowed(u32)` in `include/linux/ebpfos_services.h`; R's `e5f1ed9f6` provider rule uses it. Membership KUnit passed in KVM.
- Effects-mode read/write entries now match the canonical 304-byte call frame and compile; four baseline loads still pass in stock KVM: `results/e1-canonical-frame-stock-20261001/guest.log`.
- Admitted-load KVM: `results/e1-admitted-l1-20261001/guest.log`; policy and 2/2 service KUnit pass, four objects fail `-EINVAL` before verifier logging due to L1's BTF metadata precheck.
- Kernel `4943fb9f8` permits ordinary component BTF and upstream program-type kfuncs. KVM retest `results/e1-admission-fix-kvm-20261001/guest.log` reaches verifier, then all four reject the arena map at 0 processed insns: L1 requires one frozen ordinary ARRAY map.
- Combined single-handle read/write entry with persistent arena globals compiles (`results/e1-persistent-20261001/component.o`). Pinned libbpf resolves arena globals; real KVM `results/e1-persistent-local-libbpf-kvm-20261001/guest.log` still rejects the arena map before instruction analysis. It has not executed.
- Real KVM service KUnit: `results/e1-services-kvm-20261001/kunit-guest/guest.log`, 2 pass/0 fail. E1 effects-mode objects compile but ordinary BPF loading is correctly denied by component admission filter.
- R's live iterator scope route is committed. E1 has a compiled persistent entry, but no admitted provider or guest adapter for D; no pipe differential result yet.
- Blocked on L1's measured-state contract: its provider accepts one frozen ordinary ARRAY map, while the arena map needed for compat has no `map_get_hash`. Removing the check alone would bypass package state measurement.
- Next: design a measurable arena resource for L1 package admission, then wire the route and D's guest adapter and run a Linux-vs-compat trace in KVM.
