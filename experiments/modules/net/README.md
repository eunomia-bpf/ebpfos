# M2 network module inventory and baseline

The pinned Linux source is unchanged. `modules.config` enables `dummy` and
`veth` as modules in the shared x86_64 KVM build. `nm -u` on those `.ko` files
finds 24 and 106 undefined symbols respectively, including compiler/module
runtime symbols as well as kernel API imports. The full lists are in
`results/m2-net-20261001/{dummy,veth}-nm-u.txt`.

| Driver | Source | `.ko` text/data/BSS | Registered tables | Concurrency and effects |
|---|---:|---:|---|---|
| `dummy` | 203 lines, 5,080 B | 3,276/1,572/0 B | `net_device_ops` (7 slots), `ethtool_ops` (1), `rtnl_link_ops` (setup/validate) | No explicit IRQ, DMA, timer or sleep; packet free/timestamp, per-CPU stats, carrier and RTNL registration cross into the kernel. |
| `veth` | 2,012 lines, 48,462 B | 24,025/2,200/0 B | `net_device_ops` (15 slots, plus optional poll controller), `ethtool_ops` (9), `xdp_metadata_ops` (3), `rtnl_link_ops` (link create/delete) | No hardware IRQ or DMA; NAPI softirq, XDP, RCU, ring spinlock, page pool, peer device and skb ownership cross into the kernel. |

`compile.py` invokes Z's BPF arch scaffold, then compiles each *unmodified*
driver with Clang 18.1.3 `--target=bpf`. Both emit LLVM IR. Neither emits a
complete BPF object: dummy hits the five-register BPF call ABI at the
six-argument `alloc_netdev_mqs` import; veth hits that ABI at
`rtnl_create_link` and the 512-byte BPF stack limit in `veth_newlink`.
The separate `tools/componentizer/arena_abi_pass.cpp` packs such calls into
arena argument structs and moves large locals into per-invocation arena
frames. Allocation failure returns from the affected function. With that
pass, both full-source BPF ELFs emit; a 600-byte fixture passes the LLVM
verifier and BPF backend. Those whole-module objects still contain unresolved
packed imports and native pointers. Arena compat provides isolation, not
verification.

The module boundary exposes calls, but it does not itself isolate data:
`veth_priv` sits in `net_device` private storage and holds pointers to peer
devices, receive queues and XDP programs; those queues contain NAPI, ring
and page-pool state. Skbs arrive as foreign arguments. Dummy's counters
also live in core `net_device` state. Network L1 effects are available to
sleepable `BPF_PROG_TYPE_SYSCALL` providers. The generated `net_device_ops`
route defers `ndo_start_xmit` to a worker in component mode and preserves
native fallback. This route is validated for dummy, not NAPI or hardware
drivers.

The real four-vCPU KVM native baseline is
`results/m2-net-20261001/native-btf-stable/guest.log`: unmodified modules
with BTF loaded, dummy transmitted five packets, and veth passed 10/10 pings
across namespaces. The first module BTF failure (`native-kvm-2/guest.log`)
occurred with modules older than the shared `vmlinux`. Rebuilding the image
and modules together with `CONFIG_LOCALVERSION_AUTO=n` removed both BTF and
version-magic failures. The generated route's native side passed in
`results/m2-net-20261001/route-native-veth/guest.log` with 10 Linux entries
and 10 dummy TX packets. The same native-side route on `ve0` passed 10/10
namespace pings with 12 Linux entries.

`build-source-provider.sh` compiles unchanged `drivers/net/dummy.c` through
Z's BPF arch port at O0, extracts the six post-init `net_device_ops` methods,
and lowers their kernel API calls to typed L1 effects. The BTF-generated
route covers `ndo_start_xmit`, `ndo_validate_addr`, `ndo_set_rx_mode`,
`ndo_set_mac_address`, `ndo_get_stats64`, and `ndo_change_carrier`; `ndo_init`
stays native. Dummy has no module-private state in these methods. The
kernel-owned netdev counters, skb and address remain behind typed effects.
The experimental wrapper still maps method numbers to source functions.

The first source-component oracle is in
`results/m2-net-20261001/takeover-source-busy/guest.log`. The expanded
four-vCPU KVM oracle is `results/m2-net-20261001/dummy-all-kvm-2/guest.log`:
the stock verifier accepted the 81-instruction provider; dummy TX went 0→5
native, 5→10 after one absent-provider fault and automatic fallback, 10→15
with all six component method counters nonzero (22 entries total), and 15→20
after native rollback. One read-only stats call used native fallback because
its caller was not in sleepable context. Ping reports loss because dummy
discards packets; the oracle uses exact TX packet counts. A separate clean
L3 control provider passed the earlier `takeover-clean/guest.log` run.

Dummy cost to date: one arch `asm/vmalloc.h`, 5 lines/182 bytes; 18 local
and 50 generic arch headers reused. This six-method expansion added four
generic network effects and 63 lines to the shared service implementation.
The BTF-generated ops list is 12 lines/381 bytes; generic route 502
lines/14,012 bytes; network effect lowering pass 115 lines/5,099 bytes.
Veth's front-end diagnostic uses
`PAGE_OFFSET=0` to select the existing page-pool fallback for an unknown
compile-time kernel base.

Veth's whole-source BPF object remains diagnostic: packed imports and foreign
skb/netdev, NAPI, XDP, page-pool, and peer state need typed effects and
ownership lowering. No veth component was loaded or switched in KVM.
