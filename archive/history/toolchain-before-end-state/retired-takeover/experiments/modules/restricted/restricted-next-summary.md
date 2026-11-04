# Remaining virtqueue IRQ boundaries (2026-10-01)

`inventory_vq.py` scanned unchanged driver C and recompiled each selected
source with its saved command in the current shared Kbuild tree. Raw IR,
compiler logs and callback table are in
`results/m3-restricted-next-20261001/inventory/`.

The scan found 12 callbacks in six sources. Ten have a compiled LLVM closure
and a callback store in this build; the two `mac80211_hwsim` callbacks lack a
Kbuild command. Of the ten compiled callbacks, `random_recv_done`,
`control_intr` and `out_intr` have already passed live KVM takeover. The
remaining seven have these first reusable effect boundaries:

| Rank | Callbacks | First effect boundary | Count |
| --- | --- | --- | ---: |
| 1 | `skb_recv_done`, `skb_xmit_done` | NAPI schedule and virtqueue callback suppression; transmit also wakes a stopped netdev queue | 2 |
| 2 | `virtblk_done`, three `virtscsi_*_done` | Locked virtqueue drain, callback re-enable and request/completion delivery | 4 |
| 3 | `in_intr` | Receive buffer refill, input wake and console notification | 1 |

This is a source/IR inventory, not a BPF load or takeover result. The first
next candidate is `skb_recv_done`: its raw closure has only three imports
(`napi_schedule_prep`, `virtqueue_disable_cb`, `__napi_schedule`) and the
existing native-BTF owner binder already matched it. The NAPI effect must
preserve the source's unconditional receive-queue call count and conditional
callback suppression; those are observable state changes during live traffic.
No effect, arch header or driver-source edit was added by this scan.
