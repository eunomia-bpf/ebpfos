# Versioned live eventfd state trial

The generated BTF layout adds `component_epoch` at byte 48 (8 bytes) to
`eventfd_ctx_v2`. The old arena layout version is `5fe0c1e17e76feeed50e39d699222072e9907466d3fd84b8992b7c15b59408ef`;
the new version is `9ba4faa4eca6e55a1a532f22278f7fa95fdd4feb57ddb3dba10540d37da8a5ac`. The generated one-time migration copies
5 unchanged fields by BTF name/type/offset and zeroes the added
field. Object sizes are 48 and 56 bytes.

`experiments/m3-components/run-version-kvm.sh` ran a real four-vCPU KVM guest
with G's eventfd route gate. The live eventfd was quiesced and exported through
`G_EXPORT`; migration staged 56 -> 64 arena bytes at root 4104.
A program admitted by the stock verifier read the added field from
the staged arena and returned **305419896**, matching the value written after
migration. The candidate was discarded, the route resumed native execution,
and a read returned the original eventfd count **17**. The guest exited
successfully through the debug-exit device. Raw:
`results/m3-component-version-20261004/guest.log`, `versions.json`, and `qemu-exit-code.txt`.

This demonstrates a staged type-version upgrade and abort/rollback for one live
object. It does not publish a replacement eventfd provider or execute its
read/write methods; provider cutover remains a separate requirement. Arena
compat provides isolation, not verification. The BPF probe itself was admitted
by the stock verifier in the guest.
