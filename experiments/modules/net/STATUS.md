# M2 status (2026-10-01)

- Native `dummy.ko` and `veth.ko` build in `.build/kernel-x86_64` from pinned Linux; `nm -u` inventory: 24/106 symbols.
- Real 4-vCPU KVM native baseline passes with original module BTF: dummy TX=5; veth namespace ping 10/10. Raw: `results/m2-net-20261001/native-btf-stable/guest.log`. Stable release plus matched image/module build fixed the earlier BTF load failure.
- Unmodified sources emit BPF LLVM IR via Z's arch port. New generic arena ABI pass packs >5-argument calls and moves large locals; both full-source BPF ELFs emit. Raw: `results/m2-net-20261001/bpf-{dummy,veth}-abi-object/`.
- The ELFs have unresolved packed imports and native pointers. No stock-verifier load, netdev ops cutover or rollback yet; frame allocation failure needs contract-specific handling. Arena compat gives isolation, not verification.
- Added one arch header (`asm/vmalloc.h`, 5 lines/182 B); no L1 service yet. Current effects are sleepable syscall-only, while net TX/NAPI can be non-sleepable. Next: typed net effects, generic `net_device_ops` routing, ownership lowering and verifier/KVM takeover.
