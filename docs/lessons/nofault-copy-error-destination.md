# A failed native nofault copy did not retain its initialized destination

In run 01 of the [nested page-fault scope prototype](../../experiments/proto/nested-pagefault-scopes/README.md),
768 native eight-byte `copy_from_kernel_nofault` calls against a guard or a
crossing address left destination value `1`, despite its initialization to
`0x1122334455667788`. Twelve native case checks failed; all measured fault
counts and compiled context observations still matched. The oracle had
borrowed the preceding hand-written MOV's destination contract.

Disassembly of the actual GCC 13.3 test image shows its u64 load at function
offset `+0x39`; the error path at `+0x97` stores RAX into the destination,
decrements `current->pagefault_disabled`, and returns `-EFAULT`. The source
uses an asm-goto output through `arch_get_kernel_nofault`; exception recovery
need not supply that output with the caller's initializer. This is an
observed image behavior, not a portable promise that every failed copy writes
`1`, and not a diagnosis of a new kernel bug.

Run 02 records native status explicitly and checks copy data only on success.
All 1,536 native and 3,072 compiled reads then satisfy their separate contracts.
The BPF helper returns zero/error because `bpf_probe_read_kernel_common` in
`kernel/include/linux/bpf.h` explicitly clears its destination on negative
status. A typed compiled load also returns zero but exposes no fault status.
These three operations need separate value/status semantics even when they
share exception-table recovery. Initializing a copy buffer does not establish
its failure value; status must govern how the result is used.

Raw for both runs is retained at
`results/px3-nested-pagefault-scopes-20261010-01/` and `...-02/`.
The README analyzes both, and its neighboring CSV retains the failed checks,
corrected native statuses and compiled measurements. Run 02's compressed
build log contains the actual native-copy and module disassembly.
