# A failed native nofault copy did not retain its initialized destination

A nofault copy and a hand-written faulting MOV need not have the same failure-value contract. Initializing the caller's destination does not establish what a native copy's error path will write into it.

## What happened

On 2026-10-10 [dc2df0a4](https://github.com/eunomia-bpf/ebpfos/commit/dc2df0a4), run 01 of the [nested page-fault scope prototype](../../experiments/proto/nested-pagefault-scopes/README.md)
768 native eight-byte `copy_from_kernel_nofault` calls against a guard or a
crossing address left destination value `1`, despite its initialization to
`0x1122334455667788`. Twelve native case checks failed; all measured fault
counts and compiled context observations still matched. The oracle had
borrowed the preceding hand-written MOV's destination contract.

## Root cause

Disassembly of the actual GCC 13.3 test image shows its u64 load at function
offset `+0x39`; the error path at `+0x97` stores RAX into the destination,
decrements `current->pagefault_disabled`, and returns `-EFAULT`. The source
uses an asm-goto output through `arch_get_kernel_nofault`; exception recovery
need not supply that output with the caller's initializer. This is an
observed image behavior, not a portable promise that every failed copy writes
`1`, and not a diagnosis of a new kernel bug.

## Options and trade-offs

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

Requiring the raw MOV initializer rule produces false failures for this source API. Hard-coding the observed value 1 would instead invent a portable failure contract. Status-led success-data checks repair this fixture at modest oracle/disassembly effort; sources that observe failed destinations additionally require the exact source writes, as the [prefix control](kernel-nofault-copy-prefix.md) demonstrates. Preserving those distinctions fits [Design P4](../design.md), keeps stock checking unchanged and establishes no copy performance gain.

## Decision and rule location

The [native probe](../../experiments/proto/nested-pagefault-scopes/probe.c) owns the corrected control's status/data oracle. [Linux maccess](../../kernel/mm/maccess.c) and [the BPF helper](../../kernel/include/linux/bpf.h) define different source effects. [Design P4/Measurement](../design.md) and [AGENTS.md](../../AGENTS.md) own faithful comparisons and retained failures. No product substitution was added.

## Notice it early

Give each compared operation its own status, value and destination-write contract. Keep native disassembly for the actual failing image, and validate fault cases as well as successful reads. Reused oracle assumptions need evidence from the new operation.

## Related lessons

[Page-fault inheritance](pagefault-disable-inheritance.md), [copy prefixes](kernel-nofault-copy-prefix.md), [fault status and stores](fault-status-store-effects.md), [exception-table types](exception-table-types.md).
