# Module candidates

This is a componentization difficulty ranking, not an execution result. The
observed host (`uname -r`: 6.8.0-124-generic) has `veth`, `overlay`, `bridge`,
`nf_tables`, and related networking modules in `lsmod`; the small KVM guest
build deliberately omits many desktop devices. A more typical desktop may
also load storage, audio, Wi-Fi, and GPU modules according to its hardware.

## Block workstream M1

| Candidate | Registration boundary | Relative difficulty | Reason |
|---|---|---|---|
| `brd` | `block_device_operations.submit_bio` | Low among block drivers | RAM-backed, no explicit IRQ, DMA, or timer; page/xarray ownership and bio/page imports still need handles and effects. |
| `null_blk` | `blk_mq_ops` plus configfs | Medium | Multiple request modes, timers, workqueues, fault injection, and optional zoned support widen the import and state surface. |
| `virtio_blk` | `blk_mq_ops` plus virtqueue callbacks | High | Device queue, DMA-facing buffers, and interrupts must remain behind typed effects. |
| NVMe PCI | `blk_mq_ops` plus PCI callbacks | Very high | Hardware queues, DMA, interrupts, and reset state require a much wider hardware contract. |

`brd` and `null_blk` are selected because they exercise the two principal
block entry styles (`submit_bio` and `queue_rq`) before hardware transport is
added. The pinned `brd.ko` has 39 undefined ELF symbols (`nm -u`), including
xarray, page, bio, gendisk, locking, and module/runtime imports. Its source is
443 lines / 10,152 bytes; the module has 5,340 bytes of text, 1,388 bytes of
data, 40 bytes of BSS, and a 448,424-byte ELF including debug/BTF. Raw symbol
and size output is under `results/m1-20261001/`.

## Network workstream M2

| Candidate | Registration boundary | Relative difficulty | Reason |
|---|---|---|---|
| `dummy` | `net_device_ops` plus `rtnl_link_ops` | Low among net drivers | No hardware queue, IRQ, DMA or timer; skb ownership, per-CPU stats and carrier effects still cross the boundary. |
| `veth` | `net_device_ops`, `rtnl_link_ops`, `xdp_metadata_ops` | Medium to high | Peer devices and skb state cross namespaces; RCU, NAPI, XDP, page pool and ring locks need typed effects. |
| `virtio_net` | `net_device_ops` plus virtqueue callbacks | High | Interrupt, queue and DMA-facing state adds a device contract. |
| Hardware Wi-Fi (e.g. `iwlwifi`) | `net_device_ops` plus mac80211 and PCI callbacks | Very high | Firmware, DMA, interrupts and asynchronous device state widen ownership and rollback scope. |

The observed host loads `veth`, `bridge`, `br_netfilter`, `vxlan` and packet
filter modules (`results/m2-net-20261001/host-lsmod.txt`); the minimal guest
loaded `dummy` and `veth` explicitly. Desktop Wi-Fi and GPU modules depend on
hardware and are candidates, not measured loads here. The pinned modules have
24 (`dummy`) and 106 (`veth`) undefined ELF symbols, including compiler and
module-runtime entries as well as kernel API imports. Their registered ops
tables make dispatch edges visible, but `veth_priv` lives in `net_device`
private storage and points at foreign peer, skb, NAPI and page-pool objects.
Full imports and the native KVM workload are under `results/m2-net-20261001/`.
