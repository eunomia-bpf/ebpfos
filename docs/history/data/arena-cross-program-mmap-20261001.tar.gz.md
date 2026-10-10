# arena-cross-program-mmap-20261001.tar.gz

Reviewed 2026-10-10. Raw entry: `results/arena-cross-program-mmap-20261001.tar.gz`; named run date 2026-10-01; stored allocation 376,832 bytes.

Four-vCPU KVM probe sharing one allocated arena page between separately loaded writer/reader methods, with ordinary BPF and component-mode controls and a single-program dispatcher.

The ordinary writer and reader ran; component-mode loading of the second method failed with EBUSY (16). Both methods ran in the single-program dispatcher. Closing the writer left immediate reader admission at EBUSY; a one-second retry admitted and ran. A prior userspace mapping blocked component loading; unmapping allowed the writer, and the loaded component blocked a read-only mmap.

This supports the published lease/mapping limitation for the recorded image, not a general bound on deferred destruction or atomic live replacement. The exclusive arena compatibility mechanism was retired; current compiler admission does not inherit this result.

Existing analysis: [arena-cross-program.md](../../../docs/history/toolchain-before-end-state/arena-compat-probes/arena-cross-program.md). Supplementary extract: [arena-cross-program-mmap-20261001.tar.gz.csv](arena-cross-program-mmap-20261001.tar.gz.csv). The CSV preserves summary values and selected failure, version, input and identity observations. Repeated keys keep separate rows and source locations; QEMU exit values are recorded literally, not interpreted as generic success. Archive listing covered 7 regular files; images and objects were not extracted. Log observations use bounded head/tail previews, so the CSV line column is explicitly a preview coordinate, not a raw-file coordinate.

Recorded summary:

```text
ARENA_PAIR_RESULT component=0 writer=0 reader_fd=5 reader_errno=0 reader=0
ARENA_PAIR_RESULT component=1 writer=0 reader_fd=-1 reader_errno=16 reader=-2
ARENA_MUX_RESULT first=0 second=0
ARENA_HANDOFF_RESULT writer=0 immediate_errno=16 delayed_errno=0 reader=0
ARENA_MMAP_RESULT before=ok load_with_mapping_errno=16 writer_after_unmap=0 mmap_with_component_errno=16
ARENA_CROSS_PROGRAM_PASS
qemu_status=1
```
