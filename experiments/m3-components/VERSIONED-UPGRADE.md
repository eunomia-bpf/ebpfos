# Versioned live eventfd state trial

The generated BTF layout adds `component_epoch` at byte 48 (8 bytes) to
`eventfd_ctx_v2`. The old arena layout version is `da60cf81c63c87ccd6fde849388784cf50516954fa5910648ad2950f73eda19d`;
the new version is `effe015dc4a583b5130d9a7b3b0557462d117b937d744d3542b83a3a8fe98204`. The generated one-time migration copies
5 unchanged fields by BTF name/type/offset and zeroes the added
field; the trial then sets that field to 305419896 for the candidate probe.
Object sizes are 48 and 56 bytes.

`experiments/m3-components/run-version-kvm.sh` ran a real four-vCPU KVM guest
with Linux `7.1.8-00274-g94ef8c32f3d5-dirty` and G's eventfd route gate. The live eventfd was quiesced and exported through
`G_EXPORT`; migration staged 56 -> 64 arena bytes at root 4104.
A concurrent write on the same FD stayed blocked behind the gate throughout
migration and candidate execution. It completed after the route resumed.
A program admitted by the stock verifier read both copied `count` = **17**
and the added field = **305419896** from the staged arena. It returned their
32-bit XOR, **305419881**. A second admitted BPF program incremented both staged
fields; a BPF read-back returned **305419883**. The dirty candidate was
discarded, the route resumed native
execution, and a read returned the original eventfd count **17**. The guest exited
successfully through the debug-exit device. Raw:
`results/m3-component-version-gate-20261004/guest.log`, `versions.json`, and `qemu-exit-code.txt`.

After discovery added anonymous-field lookup metadata to `load_btf`, the
migration generator's tuple unpacking was corrected. The four-vCPU KVM rerun
again recorded the staged count/epoch probe and mutation, rollback to native
count 17, `G_VERSION_RC 0`, and `G_GUEST_EXIT status=0`. Raw:
`results/m3-component-version-api-20261004/`.

This demonstrates a staged type-version upgrade and abort/rollback for one live
object. It does not publish a replacement eventfd provider or execute its
read/write methods; provider cutover remains a separate requirement. Arena
compat provides isolation, not verification. The BPF probe itself was admitted
by the stock verifier in the guest.
