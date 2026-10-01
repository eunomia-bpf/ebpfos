# Virtqueue callback selection (2026-10-01)

`tools/componentizer/context/inventory_vq.py` scans unchanged driver C for
virtqueue registration, compiles each source through its saved x86 Kbuild
command, checks callback definitions and store sites in LLVM IR, and extracts
recursive closure imports. Raw commands, IR, logs and full table:
`results/m3-vq-inventory-20261001/automated/`.

| Driver | Selected callbacks | Kbuild IR | IR store sites | First boundary |
| --- | --- | --- | --- | --- |
| virtio_console | `control_intr`, `in_intr`, `out_intr` | pass | 1, 2, 2 | raw imports require binding |
| virtio_blk | `virtblk_done` | pass | 1 | raw imports require binding |
| virtio_net | `skb_recv_done`, `skb_xmit_done` | pass | 1, 1 | raw imports require binding |
| virtio_scsi | `virtscsi_ctrl_done`, `virtscsi_event_done`, `virtscsi_req_done` | pass | 1, 1, 3 | raw imports require binding |
| virtio-rng | `random_recv_done` | no saved command | — | absent from shared Kbuild config |
| mac80211_hwsim | `hwsim_virtio_tx_done`, `hwsim_virtio_rx_done` | no saved command | — | absent from shared Kbuild config |

This finds 12 callbacks in six sources; nine callbacks in four sources compile
from unchanged C and have registration stores usable by the existing generated
route. All nine raw closures have unresolved imports. `out_intr` already has a
private-image binding, zero-import non-sleepable BPF provider and live KVM
takeover (`virtio-console-summary.md`); the other eight have **not** been
loaded or taken over. This inventory adds zero effects, arch headers or driver
edits. The next generic work is to admit only source-matched non-sleepable
effects for a second callback and test its live route.
