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
L3 control provider passed the earlier `takeover-clean/guest.log` run. The
updated route and UAPI passed the all-six-op source oracle again in
`results/m2-net-20261001/dummy-all-final-regression-kvm/guest.log`.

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
ownership lowering. A separate hand-written L3 control provider now exercises
three generic typed effects. Peer-forward resolves the peer through registered
`ndo_get_peer_dev` under RCU, transfers the skb with the core forwarding API,
and updates software TX stats when GRO/NAPI and XDP are inactive. A peer-mode
effect reports whether private receive paths are active. In that case, a
registered native-op handle invokes the original xmit method inside its
kernel-owned context; the route counts this delegation separately. NAPI, XDP
and page-pool objects remain private to the native driver.

`run-veth-takeover-kvm.sh` disables GRO on the receiving peer and routes only
`ndo_start_xmit` using the generated method mask; other veth ops remain native.
The real four-vCPU raw run is
`results/m2-net-20261001/veth-peer-final-kvm-2/guest.log`: the stock verifier
accepted the 16-instruction control provider. Five namespace pings succeeded
in each of the native, absent-provider fault rollback, component and native
return phases; five xmit calls entered the component and one fault was counted.
TX counters rose from 2 to 23, allowing one additional ARP frame during the
fault transition. The run demonstrates bounded ordinary-path traffic across
replacement. Additional four-vCPU runs of the same four phases passed with
GRO enabled (`veth-advanced-gro-kvm/guest.log`) and with an attached XDP_PASS
program (`veth-advanced-xdp-kvm-2/guest.log`). Both recorded five delegated
native-op handle calls during component mode; the plain run
(`veth-advanced-plain-kvm/guest.log`) recorded zero. The stock verifier
admitted the expanded 23-instruction provider in each run. These runs exercise a
generic handle for private NAPI/XDP/page-pool state. They are not a
source-derived `veth_xmit` takeover or a component implementation of those
private paths. Arena compat provides isolation, not verification.

The next source step compiles unchanged `veth_get_iflink` through the BPF arch
port at O0, extracts that callback, and lowers its private peer pointer,
RCU and peer `ifindex` read to a typed peer-ifindex effect. The original
conditional callback compiles to an effect call because the effect already
returns zero when no peer exists. The generated `ndo_get_iflink` route carries
method 7 alongside the xmit control provider. In the real four-vCPU run
`results/m2-net-20261001/veth-iflink-source-final-kvm/guest.log`, the stock verifier
admitted the 30-instruction mixed provider; the source callback returned
peer ifindex 2 once during component mode, while five namespace pings
succeeded in each phase and fault rollback worked. This does not make the
transmit path source-derived.

The current `veth_xmit` extraction stops before BPF load. Its O0 IR body has
416 lines, 26 distinct call targets and direct accesses to `veth_priv`,
`veth_rq`, and `netdev_queue`; the effect pass first rejects the inlined
`pskb_may_pull` path at `skb_might_realloc`. Raw diagnostic:
`results/m2-net-20261001/veth-xmit-lowering.log`. The original method needs
typed skb preparation, queue and NAPI operations and ownership lowering
before a source-derived xmit program can be submitted to the stock verifier.

| Driver | New effect kinds in this step | Arch headers added | Kernel route/service cost | Provider and oracle cost |
|---|---:|---:|---:|---:|
| dummy, six-method expansion | 4 | 0 | 151 route lines, 63 service lines, 1 UAPI line | 81 BPF instructions; source wrapper and lowering pass changes in `bee4065` |
| veth, control and source iflink | 4: peer-forward, peer-mode, native-op handle, peer-ifindex | 0 | 49 route lines, 107 service lines, 2 UAPI lines | 28-line source build script; 131-line/6,069-byte shared lowering pass; 30-instruction mixed provider |
