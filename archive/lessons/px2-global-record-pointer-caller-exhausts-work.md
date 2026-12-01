# Global record pointers exhausted caller checking before the callee

Passing a record pointer to an outlined global function lost the verification
work benefit measured with a scalar index. Its first rejection occurred in the
caller, before independent verification could test the callee's pointer reads.

## What happened

On 2026-10-10,
[commit a27ea71f](https://github.com/eunomia-bpf/ebpfos/commit/a27ea71ff)
published the pointer-interface control.

The [record-pointer prototype](../experiments/proto/archive/loops/bpf-loop-record-pointer-argument/README.md)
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
These trade-offs fit [design compilation and verification](../../docs/design.md).

## Decision and rule location

The [primary analysis and CSVs](../experiments/proto/archive/loops/bpf-loop-record-pointer-argument/README.md)
retain a caller work-limit rejection, with no nullable-callee verdict. No
generic lowering was selected. Stock semantics and honest execution scope live
in [CONTRIBUTING.md](../../CONTRIBUTING.md); compiled memory contracts live in
[design](../../docs/design.md).

## Real-caller recurrence, 2026-10-10

[3d7d077cb](https://github.com/eunomia-bpf/ebpfos/commit/3d7d077cb) applies the already-pushed live integer-result BTF rule to real `fill_from_stack` and `arg_join_imprecise`. The [analysis and CSV](../../experiments/v-verifier/LIVE-RESULT-CALLERS-20261010.md) preserve identical executable sections and 492 load instructions. Canonical four-vCPU Linux #10 moves from a return-prototype rejection after 12,001 processed instructions to the unchanged 8,192-jump limit after 130,564. Neither caller independently admits or executes; the earlier callee's 4,096 differential pairs were not rerun. Raw: `results/v-live-result-callers-20261010.tar.gz`.

This is the same attribution trap, with a different prerequisite: removing an ABI barrier reaches more caller checking without completing it. Identical executable bytes do not mean identical verifier inputs when BTF changes. Keeping the faithful result ABI exposes the real remaining work limit; replacing callees with fixtures would test another program, and raising budgets would violate [CONTRIBUTING.md](../../CONTRIBUTING.md). A further generic source-preserving representation needs its own admission and execution evidence. No code-size or performance benefit follows from this failure transition. The complete [162136 WK result](../history/wk-runs/wk-20261010T162136Z.md) also changes other artifacts, so its six net admissions cannot be credited to this zero-admission selection.

## Notice it early

Identify the last checked function and actual terminal message before explaining
failure. Keep aggregate successful statistics separate from missing detailed
traces, and capped failure work separate from completed proof work. BTF pointer
spelling does not establish field authority or native object lifetime.

## Related lessons

[Static outlining](px2-static-record-dispatch-admits-with-more-work.md),
[global caller bounds](px2-global-loop-caller-bounds.md),
[source pointer-contract loss](btf-global-caller-range-loss.md).
