# Private file-mode closures — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Three original configured Linux bodies compile together, pass the stock
verifier and run in a private compiled caller context. Each has a complete
singleton source closure; the generic-file-open checks in `shmem_file_open`
were already inlined by the original LTO build and remain intact.

| Source body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `nonseekable_open` | 1 | 1 | 1 |
| `stream_open` | 1 | 1 | 1 |
| `shmem_file_open` | 1 | 1 | 1 |

The existing private-write design keeps the original four-byte stores to
`file.f_mode` (offset 4), masks, branches and prototypes. The write report
contains three exact source records. It grants no shared write permission,
lock state, lifetime or ownership. Static subprogram verification follows
the compiled fixture's real writable allocation.

The C++ fixture declaration builder now selects read-only pointer argument
layouts from their exact source BTF prototypes too. Previously only write
arguments selected a layout, so the read-only inode fell back to an ambiguous
tag name. Arguments unused by the IR do not select or conflict with an
accessed layout; actually used read/write parameters with different layouts
still fail. Typedef chains retain their exact source identity. This changes
fixture declarations only: no read, store, branch, pointer or executable
instruction is replaced. It introduces no native argument-access helper.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-file-mode-closures-20261007.tar.gz (record)](../../history/data/u-file-mode-closures-20261007.tar.gz.md), `results/u-file-mode-closures-20261007/final`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#file-mode-closures).
