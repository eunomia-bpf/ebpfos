# Virtqueue owner binding scan (2026-10-01)

`inventory_vq_owner.py` applied the same native-BTF owner binding used by
the live virtio-rng provider to every callback closure from the shared
virtqueue inventory. It derives `virtqueue.vdev` and `virtio_device.priv`
offsets from the build's `vmlinux`, then asks the LLVM pass to find exactly
one matching owner path in each unchanged source callback.

All **9/9** callbacks with saved Kbuild commands bound one owner path:
`control_intr`, `in_intr`, `out_intr`, `virtblk_done`, `skb_recv_done`,
`skb_xmit_done`, `virtscsi_ctrl_done`, `virtscsi_event_done`, and
`virtscsi_req_done`. The three remaining inventory entries lacked compiled
closures in this shared config (`virtio-rng` and two `mac80211_hwsim`
callbacks); virtio-rng separately bound and passed live KVM takeover using
its enabled isolated build. Raw table and per-callback logs:
`results/m3-vq-owner-scan-20261001/`.

This is an **IR binding** result, not a BPF verifier or takeover result for
the nine newly scanned closures. Their first remaining boundary is binding
their other imports to source-matched non-sleepable effects. The smallest raw
closure is `control_intr` (two imports for scheduling work); its live control
queue effect is the next candidate. This scan adds zero effects, arch headers
or driver edits.
