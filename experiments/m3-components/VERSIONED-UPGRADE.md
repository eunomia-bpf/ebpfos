# Versioned live state trials

## Canonical `pipe_buffer` owned array

The pinned canonical BTF and G's pipe arena BTF give `pipe_buffer` the same
layout version,
`1ab5bdeb29dcad44c671d4da8cc3be55bcdca1364b576e74d89d205163b03a77`.
The migration generator binds this hash to the discovered
`struct:pipe_buffer` component before emitting code; a different live BTF
layout is rejected.
`run-pipe-version-kvm.sh` generates `pipe_buffer_v2` by adding an eight-byte
`component_epoch` field at byte 40. The generated migration copies all six
old BTF fields, including the four-byte `len` field, into the 48-byte layout;
the new version is
`0e6f4ba29d916c367d3fd53af2391b54b0bdd3ece37642afd07957b0388c111e`.

In a four-vCPU KVM guest, G quiesced a live pipe and exported its graph. The
workload selected the one live `pipe_buffer` whose copied `len` was 13,
migrated all 16 entries to a new 48-byte-stride array, and repointed the
staged `pipe_inode_info.bufs` field. The owner pointer offset (152) was
derived from BTF and checked against G's generated ownership schema. The
new field in the selected entry was set to 305419896.
Stock-verifier-admitted BPF checked that the selected entry was reachable
through the staged owner, read the copied length and new field, then
incremented both in the staged copy; read-back returned the updated XOR. A
write to the same pipe stayed blocked behind the route gate. After abort, the
native pipe returned the original 13 bytes followed by that writer's byte.
The guest reported `G_PIPE_VERSION_RC 0` and `G_GUEST_EXIT status=0`. Raw:
`results/m3-pipe-version-manifest-20261004/guest.log`, `versions.json`,
and `qemu-exit-code.txt`.

The same guest ran an injected failure on a fresh live pipe. After migrating
eight of 16 entries, the generated migration rejected a one-byte-short
destination for the ninth entry with `-EINVAL`. No candidate graph was
installed. G released the export and resumed the gated route; the blocked
writer completed, and the native read returned all 14 expected bytes.
`G_PIPE_VERSION_FAULT_RC 0` records this rollback check in the same log.

The owned-array traversal, bound checks, full-array migration, and staged
owner-pointer update now run in the generic G `gm_relayout_owned` helper.
The workload supplies the generated per-object migration and identifies its
selected live buffer by the generated BTF `len` offset. The four-vCPU rerun
passed both normal and injected-failure cases with the same 16/8 migrated
entry counts. Raw: `results/m3-pipe-version-relayout-20261004/guest.log` and
`qemu-exit-code.txt`.

This ties the migration layout to a type in the pinned manifest. The guest
uses G's migration-enabled kernel variant; the layout hash comparison checks
the type relationship across the two images. It stages and aborts the owned
array as a connected graph. It does not publish a replacement pipe provider
or migrate every external reference to the array.

## Earlier eventfd trial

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
