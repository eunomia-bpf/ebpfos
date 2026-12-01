# Explicit address-transport paths in retained Native IR

RQ2/RQ4/RQ5, todo 1. Extend the existing host-only first-use survey to follow
constant aggregates/expressions, aliases and explicit SSA pointer/integer
casts, PHIs, value arms of selects, freeze and GEP base uses. Each module
retains a node/operand-edge graph and a concrete witness path to each
terminal consumer reached for a callback. Direct callee uses at a function
root stay in their existing separate count. Global initializers, stores,
call arguments/callees and other consumers stay separate. No memory load,
API implementation or object lifetime is inferred from these paths.

The real-input alloc pilot reads original Native 2470 `ir/647.bc.zst` with
installed LLVM 18, returning 0 with zero reader errors in about one second.
All 524 original first-use records equal the earlier module export. The
478 constant-array uses reach exactly `llvm.compiler.used` in section
`llvm.metadata`; the original 24 stores and 21 call arguments remain. The
one remaining comparison/select consumer is retained as an other user.
For ext4_end_io_rsv_work the direct store in ext4_alloc_inode and the
separate compiler-retention initializer are both explicitly retained.
The initializer is not counted as an independently observed live inode
or callback-object store.

The second real-input pilot reads the module for ext4_handle_error,
original `ir/227.bc.zst`, returning 0 with zero reader errors. All 325
original first-use records equal the earlier module export. Two previously
manual paths are now represented in the graph: mask_and_ack_8259A through
the PHI in init_8259A to the i8259A_chip field-7 store; start_secondary
through its constant ptrtoint expression to the initial_code store in
native_kick_ap. These agree with the earlier manually retained definitions.
The 310 array uses reach the same named compiler-retention global.

Both complete pilot exports, exact original-row comparisons, node/path
examples and global-name table stay here. Neither pilot compiles code,
runs a guest or changes the original export. No CC/LD/AR steps occur.
The optional `--ir-follow-transports` report is not a loader decision,
admission check, ownership classifier or full escape proof.

The planned full read uses the same 692 retained modules used by
2519, with four workers, the existing 12 GiB address-space bound and an
explicit CLI dry run. Record exact globals and terminal consumers by their
actual IR; do not treat unnamed or unexpected consumers as compiler
metadata. All original 77,567 first-use rows and inventory counts will be
compared separately. The completed result is in
[full-2538](full-2538/analysis.md): 692 modules, zero reader errors, all
77,567 original first-use rows byte-identical, and 53/53 original ELF
store rows with explicit IR paths. All 76,066 global terminals reach
llvm.compiler.used; 1,500 instruction terminals remain separate. The ended
worker has zero CC/LD/AR lines. Images, benchmark settings and paper stay
unchanged; this is not a memory-alias or object-lifetime closure proof.
