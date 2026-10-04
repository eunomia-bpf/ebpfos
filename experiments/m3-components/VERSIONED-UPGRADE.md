# Versioned live pipe state trial

Generated from `results/m3-version-publication-20261004/kvm-final/versions.json` and `guest.log`.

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
offsets are 4104 and 4912.
BPF compiler: `Ubuntu clang version 18.1.3 (1ubuntu1)`.
Fixture compiler: `cc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0`. The guest's stock verifier
admits the accessors and the caller through the existing L1 root-call kfunc.
Arena compat provides isolation, not verification of the migrated graph.
A concurrent pipe writer remains gated during migration and publication.

The caller keeps its loaded program while L1 publishes generated old-layout
accessors at epoch **1**, then the new-layout accessors at epoch
**2**. Root calls check the observed publication epoch and owner
reachability; they read the copied and added fields, mutate both, and read back
the mutation. Rollback publishes a fresh old-layout package over the preserved
original graph at epoch **3** and reads the original copied field.
Admission grants are single-use: the first attempt to reuse the old grant
failed with `EALREADY`; rollback therefore loads and seals a fresh package,
using separate maps. The earlier libbpf prototype mismatch was resolved by
generating the caller's complete kfunc types from this guest's BTF.

After package rollback, the fixture releases G and resumes native execution. The read
returns all **14** original bytes including the queued writer's byte.
On a fresh live pipe, an injected short target fails after **8**
migrated entries with `EINVAL` before candidate installation; native
rollback again returns **14** bytes. Both trial return codes and the
guest exit status are zero. Raw output is in `results/m3-version-publication-20261004/kvm-final`; large build
artifacts remain in `.build/m3-g-migrate/`.

Publication and rollback are measured for generated diagnostic state
accessors over the G-exported graph. The original pipe read/write provider
still has unresolved lock/wait/wake and lifetime effects; its methods are
not replaced by these accessors. External references are not all migrated,
and native page references remain borrowed. This step adds no compiled kernel
functions or composed BusyBox functions; the component census is unchanged.
