# E1 status (2026-10-01)

- Upstream Linux 7.1.8 from kernel.org; its `fs/pipe.c` is byte identical to pinned `kernel/fs/pipe.c`.
- Real 4-vCPU, 3072 MiB KVM final load: `results/e1-phase2-final2-20261001/guest.log`. All four reduced pipe bodies load on the stock verifier: poll 122, release 264, read 584, write 4159 processed insns.
- Read object: 64 B largest frame, four BPF call frames, 112 B largest summed frames. Write: 88 B, two frames, 88 B. These stack figures are compiled-object estimates; raw disassembly is alongside the guest log.
- Real arena alloc/free and anonymous page release load. Twelve of 18 operation kinds remain diagnostic stubs. Arena refcount decrement requires a real component lock.
- Service probes: `results/e1-phase2-service-probes2-20261001/guest.log` (stack user-copy and map-value lock pass; arena user-copy, user-write, arena lock, and socket signal fail). Syscall write also rejected `bpf_send_signal`.
- Blocker sequence: arena pointer cast → `arg:arena` tags → read 8193-jump complexity / write global arena return. Source outlining and a static helper resolved the last two.
- Verdict: this regex-based feasibility harness is not the componentizer or a semantic pipe implementation. Arena-SFI is isolation, not verification. Stock BPF admits reduced control flow; full compat needs typed L1 effects for lock/wait, copy, wake/poll/fasync, signal, and lifecycle accounting.
- Next: implement and test those L1 services with the runtime lane before claiming semantic viability; then revisit `mm/shmem.c`.
