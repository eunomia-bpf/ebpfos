# Global record pointers exhausted caller checking before the callee

Passing a record pointer to an outlined global function lost the verification
work benefit measured with a scalar index. Its first rejection occurred in the
caller, before independent verification could test the callee's pointer reads.

## What happened

On 2026-10-10,
[commit a27ea71f](https://github.com/eunomia-bpf/ebpfos/commit/a27ea71ff)
published the pointer-interface control.

The [record-pointer prototype](../../experiments/proto/bpf-loop-record-pointer-argument/README.md)
compared static and global noinline dispatch for the same bound-40 four-visit
loop. Both read a three-word record and call the same eight global recurrences.
Stock Linux 7.1.8 #10 in one-vCPU KVM rejected the global version at 1,000,001
processed instructions, 38,628 total/215 peak states; static admitted at
889,951 instructions, 42,774 total/1,741 peak states. The static program matched
656 bounded oracle cases, and both native builds matched 1,312. Compressed raw:
`results/proto-bpf-loop-record-pointer-argument-20261010/`; analysis and adjacent
CSV retain verdicts, selected failure states, code/BTF and execution counts.

## Root cause

Address formation moved into seven caller sites: dispatcher code shrank from
32 to 28 BPF slots, caller code grew from 123 to 150, and caller frame shrank
from 48 to 40 bytes. Current static/global instruction bytes match; their call
relocations and BTF linkage differ. The global log assumes the callee valid but
exhausts work at caller slot 28 before independent dispatcher validation starts.
A specific state-pruning cause is not established by this retained trace.

Stock source derives the unannotated global pointer as nullable whole-record
memory; BTF retains the const/volatile 24-byte struct. This source fact does not
establish the outcome of the unexecuted callee check. An early interpretation
attributed the rejection to nullability; inspection of the complete log
corrected it to caller work exhaustion. The earlier scalar-global control's
7,018 completed instructions cannot be treated as the same proof with a
pointer word substituted: address code and call checks also changed.

## Options and trade-offs

Static caller context admits this bounded fixture, with substantial work.
A smaller global caller can isolate the pointer contract in a future prototype;
this experiment supplies no nullability annotation or semantic change to Linux.
Inlining, scalar addressing and pointer interfaces have separate code and
verification costs. Retaining a real record pointer preserves the source
interface but increases caller address work here; a scalar index leaves that
work in the dispatcher and changes the interface contract. A generic compiler
must justify either representation against Linux's actual object accesses,
not select it merely because a bounded fixture admits. Smaller scoped controls
cost another experiment but can isolate the unreached callee contract. All
choices keep stock limits; no cycle measurement or general WK gain follows.
These trade-offs fit [design compilation and verification](../design.md).

## Decision and rule location

The [primary analysis and CSVs](../../experiments/proto/bpf-loop-record-pointer-argument/README.md)
retain a caller work-limit rejection, with no nullable-callee verdict. No
generic lowering was selected. Stock semantics and honest execution scope live
in [AGENTS.md](../../AGENTS.md); compiled memory contracts live in
[design](../design.md).

## Notice it early

Identify the last checked function and actual terminal message before explaining
failure. Keep aggregate successful statistics separate from missing detailed
traces, and capped failure work separate from completed proof work. BTF pointer
spelling does not establish field authority or native object lifetime.

## Related lessons

[Static outlining](px2-static-record-dispatch-admits-with-more-work.md),
[global caller bounds](px2-global-loop-caller-bounds.md),
[source pointer-contract loss](source-global-pointer-contract-loss.md).
