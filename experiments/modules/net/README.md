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
These diagnostics are before verifier load. The IR still has native pointers
and unresolved imports, with no arena ownership rewrite or typed network L1
services. Arena compat would provide isolation, not verification.

The module boundary exposes calls, but it does not itself isolate data:
`veth_priv` sits in `net_device` private storage and holds pointers to peer
devices, receive queues and XDP programs; those queues contain NAPI, ring
and page-pool state. Skbs arrive as foreign arguments. Dummy's counters
also live in core `net_device` state. The current L1 effect kfuncs are
registered for sleepable `BPF_PROG_TYPE_SYSCALL` programs, while network TX
and NAPI paths include non-sleepable contexts; they cannot be reused as-is.

The real four-vCPU KVM native baseline is
`results/m2-net-20261001/native-kvm-4/guest.log`: dummy transmitted five
packets, and veth passed 10/10 pings across namespaces. The guest uses
BTF-free copies of the native modules because the first run's unmodified
`.ko` files failed module BTF validation (`native-kvm-2/guest.log`); the
original `.ko` files and BTF remain intact. This is a native workload
baseline, not a component load or live-replacement result.

Incremental arch cost: one new `asm/vmalloc.h`, 5 lines/182 bytes, with no
new L1 service yet. The compilation reused 18 local and 50 generic arch
headers. Veth's front-end diagnostic uses `PAGE_OFFSET=0` to select the
existing page-pool fallback for an unknown compile-time kernel base.

Next: Z's ownership-to-arena and handle lowering must reach network object
fields; typed skb/netdev/NAPI effects and a generic `net_device_ops` route
must exist before a stock-verifier load and cutover can be tested. The current
L1 service set has no network route.
