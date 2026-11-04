# Original FIFO closure review — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**91/21,462 configured-image functions confirmed closure-complete (0.4240%),
in checked private caller contexts.** This adds the original `__kfifo_init`,
`__kfifo_in`, `__kfifo_out` and `__kfifo_out_peek` as one selection. The49
selections have78,912 separately run native/BPF pairs with zero differences.
None of the four new roots is in the1,012-function BusyBox trace. No complete
subsystem or runtime switch is admitted.

U commit0888ed23 extracts all four bodies unchanged from the saved canonical
LLVM18.1.3 linked IR, using its saved raw BTF. The source graph has four
definitions and no external source dependency. C++ LLVM MC lowers the
constructor's BSR and six dynamic copies; original memory barriers and cursor
updates remain. C++ declares13 exact source write paths: six scalar fields,
one borrowed pointer-argument store, two stores through the descriptor's
loaded byte/void `data` field and four raw output-byte stores. These paths
describe source accesses; they do not grant authority over another owner's
objects or establish pointee bounds or lifetime.

The replay freezes the committed C/C++ and checks its recorded source
identities. The whole canonical IR, raw BTF, config, image and libbpf hashes
match. Original extraction, write declarations, ordinary constructor
placement, minimum-distance range lowering and native ABI adjustment reproduce
the source, closure, final and oracle bitcode and generated header exactly.
The current shared driver is edited, so a virtual-file overlay supplies the
committed driver and regenerated header at their original paths. The first
replay omitted the recorded `P_X86_TABLE` environment; its failure is retained
as an orchestration error, then corrected from the committed command.

Standard LLVM BTF emission consults source-line files again. Supplying the
committed driver/header and canonical kernel source in an isolated file tree
reproduces the **complete original ELF object byte-for-byte**. The initial
BTF-line mismatch is retained. No shared files, instructions, verifier rule or
budget are changed.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [Saved byte-FIFO analysis and CSV](../../archive/history/data/m2-kfifo-round-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#kfifo-review).
