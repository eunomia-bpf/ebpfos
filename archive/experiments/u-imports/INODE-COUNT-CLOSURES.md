# Private inode byte accounting — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Three original Linux `2d3e88d9f` / LLVM18.1.3 bodies compile, pass the stock
verifier and run in a private compiled caller context. Each body has a closed
singleton source closure; all three are linked and admitted together.

| Original source body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `inode_set_bytes` | 1 | 1 | 1 |
| `__inode_add_bytes` | 1 | 1 | 1 |
| `__inode_sub_bytes` | 1 | 1 | 1 |

The existing C++ write analysis records nine source write sites, covering
exactly `inode.i_blocks` (eight bytes at offset 112) and `inode.i_bytes` (two
bytes at offset 108). Source stores, arithmetic shifts, carry/borrow branches
and original prototypes are retained. No compiler rule or kernel change is
needed. The declarations describe the source footprint; they grant no shared
write authority. Static subprogram checking preserves the actual caller's
writable allocation facts.

The fixture owns an unpublished, ordinary 504-byte source-layout inode.
The original `inode_set_bytes` export constructs its accounting fields;
the test then adds and subtracts, or subtracts and adds, through the original
source exports. BTF-generated fixture declarations include size and offset
assertions. No live native inode is supplied, copied, replaced or routed.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-inode-count-closures-20261007.tar.gz](../../results/u-inode-count-closures-20261007.tar.gz), `results/u-inode-count-closures-20261007/repeat`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#inode-count-closures).
