# Versioned live eventfd state trial

The generated BTF layout adds `component_epoch` at byte 48 (8 bytes) to
`eventfd_ctx_v2`. The old arena layout version is `ea0e038ca481dc231fa640f400c53b1d33b6d45e6833badeae1d6e8b45b3b4b1`;
the new version is `da7d5ef2241eb60096b06f0dccc046c4787415d7bb6780f6e5c4c92a55477640`. The generated one-time migration copies
5 unchanged fields by BTF name/type/offset and zeroes the added
field. Object sizes are 48 and 56 bytes.

`experiments/m3-components/run-version-kvm.sh` ran a real four-vCPU KVM guest
with G's eventfd route gate. The live eventfd was quiesced and exported through
`G_EXPORT`; migration staged 56 -> 64 arena bytes at root 4104.
A program admitted by the stock verifier read both copied `count` = **17**
and the added field = **305419896** from the staged arena. It returned their
32-bit XOR, **305419881**. The candidate was discarded, the route resumed native
execution, and a read returned the original eventfd count **17**. The guest exited
successfully through the debug-exit device. Raw:
`results/m3-component-version-20261004/guest.log`, `versions.json`, and `qemu-exit-code.txt`.

This demonstrates a staged type-version upgrade and abort/rollback for one live
object. It does not publish a replacement eventfd provider or execute its
read/write methods; provider cutover remains a separate requirement. Arena
compat provides isolation, not verification. The BPF probe itself was admitted
by the stock verifier in the guest.
