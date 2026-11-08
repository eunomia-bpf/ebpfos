# Identity-only callback tables in the BusyBox set (2026-10-03)

The arena ABI pass now retains an immutable local/hidden global's address but
clears its callback-filled initializer when every use in the extracted unit is
a direct pointer-equality comparison. The unit cannot read those fields, so
the original initializer only imports callback definitions that the unit does
not call. The pass also removes unused function declarations and their dead
constant users, which otherwise leave stale BTF imports or data-map entries.
Globals that are stored, loaded, or passed to a call retain their initializer.

The latest complete control is
`results/u-busybox-dead-code-20261003/full/coverage.tsv`; this candidate is
`results/p-identity-20261003/full/coverage.tsv`. Both select the same 990
BusyBox-traced function names from the same Clang/LLVM 18.1.3 optimized IR and
Linux 7.1.8 four-vCPU KVM image (SHA-256
`6660ff9e18aa5198ba5b05c5bcc414f9516faea62114288feeb297a5d66e0697`).
Both use the same generated form table, checked entry map, options, and pass
source snapshots except `arena_abi_pass.cpp`; both guest batches ended with
`F_GUEST_END`. The candidate kept BPF compilation at **156/990** and raised
stock-verifier admissions from **53/990 to 54/990**, with no lost admissions.
The only new pass is `memfd_check_seals_mmap` (ID 12590): its copied
`shmem_aops` initializer previously imported `noop_dirty_folio` through BTF;
the source unit only compares the table's address. It now loads and passes the
stock verifier. Five other unresolved BTF cases remain in this candidate.

The earlier `results/u-busybox-ipi-20261003/candidate-full/` baseline had
156 compiled and 45 admitted; the newer control's generic dead-code and
checked-entry changes already account for eight of the nine admissions in a
comparison against that older run. The paired current gain attributable to
this pass is one admission. These are synthetic-entry loads, not composed
execution of the source functions. Arena compat isolation is not verifier
admission or a correctness proof.
