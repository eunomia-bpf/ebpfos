# User-memory selection and compiler retries — 2026-10-07

**Headline unchanged: 72/21,462 configured-image functions confirmed
closure-complete (0.3355%).** This review adds no admission, stock-load
failure or paired KVM case. The ledger now retains four composed compiler
attempts: two original selections and two retries. Eighteen load-control
contexts remain separate. Native objects here are unexecuted diagnostics.

## Original user-memory attempt

V `87acca96` selects `_copy_from_user` and `check_zeroed_user` from canonical
Linux `2d3e88d9f`. The C-level graph contains two definitions, no source
globals and twelve assembly sites. MC lowering of this original module
returns **-6** before BPF generation, stock load or KVM execution. The first
unsupported site materializes the runtime user-address limit in
`check_zeroed_user`; every unsupported diagnostic is retained.

| Compiler obligation | Unsupported sites |
| --- | ---: |
| Runtime user-address limit | 2 |
| User-access state: STAC/CLAC | 5 |
| Speculation barrier | 1 |
| Faulting user load with `callbr` fixup | 2 |
| Unsigned pointer clipping | 1 |
| Copy alternative and exception fixup | 1 |

M2 rebuilds the archived C++ LLVM/libbpf extractor against saved matching
linked IR and raw BTF. Original selected `closure.bc`, `types.h` and
`source-closure.tsv` reproduce byte-for-byte. Only the replay helper's command
label changes; the source-selection arguments remain recorded unchanged.
The persistent ELF discrepancy is not used to repin the source cohort.

After the actual MC failure, the producer runs the existing generic C++
intrinsic-loop pass and native code generation as diagnostics. Original
native undefined symbols are `memset` and `rep_movs_alternative`; after
intrinsic lowering only the copy alternative remains. M2 rebuilds the
archived pass and reproduces `intrinsic-loops.bc` exactly. This transformed
module was not separately MC-lowered or stock-admitted in that attempt.

The read-only C++ LLVM
[assembly inventory](../../tools/componentizer/idioms/inline_assembly_inventory.cpp)
confirms all twelve assembly texts, constraints, flags and recorded indirect
fault destinations remain equal across this intrinsic lowering. Both
faulting `callbr` sites retain their `.loopexit5` destination; one memset
intrinsic becomes zero. Opcode/name equality is a structural observation,
not a CFG equivalence, fault-semantic or memory-ordering proof. Python only
orchestrates these checks and reports their results.

## Actual composed retries

The producer's completed retry outputs are frozen in this review. Their
original selected source/BTF projection bytes equal the independently
replayed earlier projections. This comparison does not claim an independent
replay of the changed MC pipeline. Actual commands, return codes, selected
input inventories and all remaining diagnostics are preserved.

| Selection | Passes before MC | Unsupported sites | Remaining machine dependencies |
| --- | --- | ---: | --- |
| RCU enter/read/exit | Existing section convention interpreter | 7 (four current-CPU counter operations, two scheduler-thunk calls, one trap) | Two source edges to `preempt_schedule_thunk` |
| User-memory | Section interpretation, unsigned pointer-clamp lowering | 11 (same original clusters except clipping) | `_copy_from_user` → `rep_movs_alternative` |

The RCU retry (`d72ee6e9`) places the existing `.smp_locks` interpreter before
MC. The compare/exchange site is no longer unsupported; the original
eight-site attempt remains history. Neither the original nor corrected
attempt establishes the scheduler thunk or its full callee closure.

The user-memory retry lowers exactly one unsigned pointer clamp before MC.
Its actual MC input is `clamped.bc`; it still returns -6. The read-only
inventory observes eleven assembly sites and both retained `callbr` fault
destinations. Its later intrinsic-loop/native diagnostic still uses the
original selected module and leaves `rep_movs_alternative` unresolved.
The clamp's scalar host/BPF code-generation checks are not user transfers,
fault recovery or KVM closure tests. No admission or generally handled
user-copy/RCU idiom follows from either retry.

## End-state obligations

The runtime user-address-limit record, actual alternative selection,
access-state and speculation ordering, faulting loads/copy, exception
branches and machine callee still require their compiled/KOperation
representation. A copy must retain Linux's copied prefix, uncopied count and
tail zeroing under partial faults. Valid-only inputs, dropping fixups or
substituting a whole-buffer native wrapper cannot discharge those paths.
The complete owner-export input, real faults and separate native oracle
have not been exercised. There is no first verifier failure for these
compiler attempts; the historical idiom/failure association is unchanged.

These are also dependencies of subsystem entry, wait, scheduler and
switching closures. No complete subsystem or concurrent compiled switch is
admitted. Candidate envelope sizes and the pipe recommendation remain
unchanged; compiler retries supply no closure-wide coverage credit.

## Raw evidence

Original user-memory producer:
`results/v-user-memory-loops-closure-20261007.tar.gz`, SHA256
`f14be2e98e51d06108d113299aa485b002123fb3c73d8fd2bf42408debd300c2`.
Completed retries are snapshotted from
`results/v-rcu-section-closure-20261007/` and
`results/v-user-memory-clamp-closure-20261007/` with every copied file's hash.
Producer outputs are not overwritten or removed.

M2: `results/m2-user-memory-stage-review-20261007.tar.gz` retains original
and diagnostic selected IR, source/intrinsic replay commands, structural
inventories, retry snapshots, raw failures and regenerated census. Selected
projection IR is cited here; large original IR/images stay canonical.
Every archive payload is read back and hash-compared before removing M2's
expanded output. [Attempt ledger](closure-compilation-attempts.json) retains
historical versus retry selections without counting roots twice as load
failures. Removed product-path Python generators: **0/82**.
