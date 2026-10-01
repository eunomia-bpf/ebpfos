# M2 status (2026-10-01)

- Native `dummy.ko` and `veth.ko` build in `.build/kernel-x86_64` from pinned Linux; `nm -u` inventory: 24/106 symbols.
- Real 4-vCPU KVM native baseline passes: dummy TX=5; veth namespace ping 10/10. Raw: `results/m2-net-20261001/native-kvm-4/guest.log`.
- Unmodified sources emit BPF LLVM IR via Z's arch port. Raw commands/IR: `results/m2-net-20261001/bpf-{dummy,veth}-ir/`.
- BPF object emission fails before verifier: dummy `alloc_netdev_mqs` has >5 args; veth `rtnl_create_link` has >5 args and `veth_newlink` exceeds 512-B stack. Raw: `results/m2-net-20261001/bpf-{dummy,veth}-object/compile.log`.
- No arena/typed network imports, stock-verifier load, netdev ops cutover or rollback yet. Arena compat gives isolation, not verification.
- Added one arch header (`asm/vmalloc.h`, 5 lines/182 B); no L1 service. Current effects are sleepable syscall-only, while net TX/NAPI can be non-sleepable. Next: generic import/ownership lowering and `net_device_ops` routing; kernel changes are outside M2's authorization.
