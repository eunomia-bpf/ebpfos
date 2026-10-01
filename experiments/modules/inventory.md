# Module candidates

This is a componentization difficulty ranking, not an execution result. The
observed host (`uname -r`: 6.8.0-124-generic) has `veth`, `overlay`, `bridge`,
`nf_tables`, and related networking modules in `lsmod`; the small KVM guest
build deliberately omits many desktop devices. A more typical desktop may
also load storage, audio, Wi-Fi, and GPU modules according to its hardware.

## Block lane M1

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
