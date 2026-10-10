# Global record pointers exhausted caller checking before the callee

Passing a record pointer to an outlined global function lost the verification
work benefit measured with a scalar index. Its first rejection occurred in the
caller, before independent verification could test the callee's pointer reads.

## What happened

The [record-pointer prototype](../../experiments/proto/bpf-loop-record-pointer-argument/README.md)
compared static and global noinline dispatch for the same bound-40 four-visit
loop. Both read a three-word record and call the same eight global recurrences.
Stock Linux 7.1.8 #10 in one-vCPU KVM rejected the global version at 1,000,001
processed instructions, 38,628 total/215 peak states; static admitted at
889,951 instructions, 42,774 total/1,741 peak states. The static program matched
656 bounded oracle cases, and both native builds matched 1,312. Compressed raw:
`results/proto-bpf-loop-record-pointer-argument-20261010/`; analysis and adjacent
CSV retain verdicts, selected failure states, code/BTF and execution counts.

## Cause and limits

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
verification costs. No cycle measurement or general WK gain follows.

## Notice it early

Identify the last checked function and actual terminal message before explaining
failure. Keep aggregate successful statistics separate from missing detailed
traces, and capped failure work separate from completed proof work. BTF pointer
spelling does not establish field authority or native object lifetime.

## Rule location and related lessons

Stock semantics and honest execution scope remain in [AGENTS.md](../../AGENTS.md);
compilation and memory contracts remain in [design](../design.md).
[Static outlining](px2-static-record-dispatch-admits-with-more-work.md),
[global caller bounds](px2-global-loop-caller-bounds.md),
[source pointer-contract loss](source-global-pointer-contract-loss.md).
