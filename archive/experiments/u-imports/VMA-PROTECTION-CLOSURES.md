# Private VMA protection closure — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The original canonical Linux `2d3e88d9f` / LLVM18.1.3 source closure compiles,
passes the stock verifier and runs together:

| Source body | Compiled | Stock admitted | Running | New configured-image credit |
| --- | ---: | ---: | ---: | ---: |
| `vma_set_page_prot` | 1 | 1 | 1 | 1 |
| `vma_wants_writenotify` | 1 | 1 | 1 | 0 |
| `vma_fs_can_writeback` | 1 | 1 | 1 | 0 |

The two helpers repeat [V's earlier closure](../../../experiments/v-verifier/TYPE-CLOSURE-VMA-NOTIFY.md).
The new writer is in the matching saved image map and historical BusyBox trace
(38 events). Both source call edges remain, and the actual admitted program
contains all three source bodies, the driver and its fixture callback. The
object has **zero undefined symbols and external source implementations**.

The source protection computation, notification branch and local volatile
read stay intact. The write analysis records exactly the original volatile
eight-byte `vm_area_struct.vm_page_prot.pgprot` store at offset 24; five other
write records describe private source stack operations. The current C++
component linker retains actual `protection_map`, `__supported_pte_mask` and
zero-initialized `noop_backing_dev_info` definitions. No protection table,
protection algorithm or native object is recreated by the fixture.

The production instruction pass now invokes the existing LLVM MC private
bit-string-update lifter, previously reached by V's diagnostic pipeline.
The two source non-LOCK bit updates lift (`changed=2 unmapped=0`), retaining
volatile accesses and compiler barriers. Aligned, unescaped private storage
and unused flags remain required; shared, published, unaligned or LOCK
updates remain unsupported. No new native primitive or verifier permission
is introduced.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-vma-protection-closures-20261007.tar.gz (record)](../../history/data/u-vma-protection-closures-20261007.tar.gz.md), `results/u-vma-protection-closures-20261007`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#vma-protection-closures).
