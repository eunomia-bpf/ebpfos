# Versioned live pipe state trial

Generated from `results/m3-stable-type-version-20261004/kvm/versions.json` and `guest.log`.

The discovered `struct:pipe_buffer` keeps its logical BTF name,
`pipe_buffer`, across the upgrade. The old layout hash is
`1ab5bdeb29dcad44c671d4da8cc3be55bcdca1364b576e74d89d205163b03a77`; the new layout hash is `5d4d802a0eb472b9732a3a4d43112e99d89b76728d42dc8a2f710a8c3a51a706`.
The tool preserves the original type ID and references and adds `component_epoch`
at byte 40 (8 bytes). Sizes change from 40 to
48 bytes; the generated migration copies 6
unchanged BTF fields and zeroes the added field. Its old hash is bound to
the pinned canonical component manifest before code emission.

The real four-vCPU KVM guest runs Linux `7.1.8-00274-g94ef8c32f3d5-dirty` with G's existing arena
migration path. G gates both live pipe FDs and exports the connected graph
at quiesce. `gm_relayout_owned` migrates all **16** buffer entries,
repointing `pipe_inode_info.bufs` at BTF byte offset 152.
The selected entry contains 13 copied bytes; owner and child arena
offsets are 4104 and 4912. Stock-verifier-admitted BPF checks owner
reachability, reads the copied and added fields, mutates both and reads back
the result. A concurrent pipe writer remains gated during migration.

Abort discards the dirty candidate and resumes native execution. The read
returns all **14** original bytes including the queued writer's byte.
On a fresh live pipe, an injected short target fails after **8**
migrated entries with `EINVAL` before candidate installation; native
rollback again returns **14** bytes. Both trial return codes and the
guest exit status are zero. Raw output is in `results/m3-stable-type-version-20261004/kvm`; large build
artifacts remain in `.build/m3-g-migrate/`.

This is connected state staging and rollback, not published provider
replacement. The generated pipe read/write provider still has unresolved
lock/wait/wake and lifetime effects. External references are not all migrated.
Arena compat provides isolation, not verification; only the diagnostic BPF
probe and mutation programs are admitted by the stock verifier here.
