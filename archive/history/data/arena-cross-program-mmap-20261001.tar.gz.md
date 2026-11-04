# arena-cross-program-mmap-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Reviewed 2026-10-10. Raw entry: `results/arena-cross-program-mmap-20261001.tar.gz`; named run date 2026-10-01; stored allocation 376,832 bytes.

Four-vCPU KVM probe sharing one allocated arena page between separately loaded writer/reader methods, with ordinary BPF and component-mode controls and a single-program dispatcher.

The ordinary writer and reader ran; component-mode loading of the second method failed with EBUSY (16). Both methods ran in the single-program dispatcher. Closing the writer left immediate reader admission at EBUSY; a one-second retry admitted and ran. A prior userspace mapping blocked component loading; unmapping allowed the writer, and the loaded component blocked a read-only mmap.

This supports the published lease/mapping limitation for the recorded image, not a general bound on deferred destruction or atomic live replacement. The exclusive arena compatibility mechanism was retired; current compiler admission does not inherit this result.

Existing analysis: [arena-cross-program.md](../../../docs/history/toolchain-before-end-state/arena-compat-probes/arena-cross-program.md). CSV extracts: [arena-cross-program-mmap-20261001.tar.gz.key-001.csv](arena-cross-program-mmap-20261001.tar.gz.key-001.csv).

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
