# Source-derived veth xmit (2026-10-01)

- Input: unchanged `kernel/drivers/net/veth.c`, Clang/LLVM 18.1.3. M1's
  generic foreign-handle pass lowers 13 skb crossings; the net effect pass
  specializes the plain receive path. The final provider has 81 BPF
  instructions and only typed L1 imports. No arch header was added.
- New veth xmit cost: 8 effect kinds (~110 kernel service lines), 13 contract
  rows, and 48 net lowering lines. NAPI, XDP, and page-pool stay behind the
  counted native `ndo_start_xmit` handle.
- Real four-vCPU KVM raw logs:
  `results/m2-net-20261001/veth-source-{plain,gro,xdp}-kvm/guest.log`.
  Each passed stock verifier admission and four five-ping phases across
  native, absent-provider fault rollback, component, and native return.
  Component xmit entries: 5 per run. Native handle entries: 0/5/5 for
  plain/GRO/XDP. Each recorded one fault and no failed ping phase.
- The initial snapshot kernel reported `7.1.8-00156-gdffaffb6e134-dirty`
  because concurrent E1 mutex-effect work in `services.c` was present during
  that build. The skb effects landed at `716cc3f15` and the plain forwarding
  effects at `6ecf1860f`. A separate build from the parent gitlink
  `dffaffb6e134` passed all three veth modes on a clean KVM image; see
  `clean-kvm-summary.md`.
- Arena compatibility provides isolation, not verification.
