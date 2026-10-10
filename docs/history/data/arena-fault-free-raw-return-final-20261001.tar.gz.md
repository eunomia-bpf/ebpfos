# arena-fault-free-raw-return-final-20261001.tar.gz

Reviewed 2026-10-10. Raw entry: `results/arena-fault-free-raw-return-final-20261001.tar.gz`; named run date 2026-10-01; stored allocation 376,832 bytes.

Four-vCPU KVM single-page probe reading/storing an unpopulated arena address, then allocating and writing 41; free variants additionally compare address representations.

The empty read and write/read returned zero; allocation returned zeroed storage and the populated write/read returned 41. Freeing with the original arena representation cleared the old access and allowed reallocation. Passing the allocator return without a cast also allowed the next allocation (value=0).

These remain observations for one page and the saved image, not object memory-safety or lifetime proofs. The retired arena compatibility design is not the current typed-object compiler design.

Existing analysis: [arena-fault-semantics.md](../../../docs/history/toolchain-before-end-state/arena-compat-probes/arena-fault-semantics.md), [arena-free-representation.md](../../../docs/lessons/arena-free-representation.md). Supplementary extract: [arena-fault-free-raw-return-final-20261001.tar.gz.csv](arena-fault-free-raw-return-final-20261001.tar.gz.csv). The CSV preserves summary values and selected failure, version, input and identity observations. Repeated keys keep separate rows and source locations; QEMU exit values are recorded literally, not interpreted as generic success. Archive listing covered 9 regular files; images and objects were not extracted. Log observations use bounded head/tail previews, so the CSV line column is explicitly a preview coordinate, not a raw-file coordinate.

Recorded summary:

```text
Booting from ROM...ARENA_FAULT_RESULT read_empty=0 write_then_read_empty=0 after_alloc=0 after_write=41
ARENA_FREE_RESULT free=0 read_immediate=0 write_then_read_immediate=0 read_after_1s=0 after_realloc=0
ARENA_RAW_RETURN_RESULT value=0
ARENA_FAULT_SEMANTICS_PASS
qemu_status=1
```
