# Checked arguments for embedded native inputs

The compiler now carries a native function's required object input through a
**constant, nonnegative embedded-member address** to the enclosing compiled
function argument. Every caller must supply that typed, live enclosing object.
This adds a checked precondition; it does not infer that a byte buffer, field
reload or arbitrary argument is trusted.

The complete paired **26-function ownership group gains zero admissions**.
Only `free_fs_struct` changes. Before, its first embedded `path` argument to
`path_put` is rejected for lacking trust. After, the enclosing `fs_struct`
argument has the required contract, and the test caller is rejected for
passing a map value. Its later cache-pointer reload remains an independent
lifetime obligation; it was not checked after that caller rejection. All 25
other objects and all 26 write-authority tables are byte-identical.
[The complete paired verdicts and representative records](data.csv) retain
these distinctions. No original BusyBox function execution is claimed.

WK's newer [125904Z run](../../../archive/history/wk-runs/wk-busybox-open-scope-20261014T125904Z-result/analysis.md)
leaves **19 ownership failures**, still the largest U group, among 51 U
failures. All 19 are included in this 26-root selection. Seven earlier U
ownership rows moved to other causes/owners; no admission count changed.
Our paired check uses the earlier matching image and recipes, so it is not a
measurement of the newer image. This rule remains pending WK acceptance.

## Compiler rule

The native declaration and call retain their original matching-image
prototype and source synchronization annotations. The compiler follows only
constant LLVM GEP displacements, checks signed overflow and address space,
and resolves the exact member within the complete original BTF layout. It
walks ordinary embedded structures and transparent typedefs. Pointer fields,
arrays, unions, padding, bitfields, qualified subobjects, negative or dynamic
displacements and ambiguous enclosing descriptions provide no contract.
Existing unconditional/native-forwarding and source non-null conditions still
apply. Every source instruction and call operand remains unchanged.

The image may describe ordinary, RCU-qualified and per-CPU-qualified pointers
to the same record. The enclosing source formal is ordinary, so only its
ordinary pointer description is eligible. Qualified descriptions retain their
separate contracts; they are not erased to resolve nominal ambiguity. Thirty-
eight host controls pass, including positive displaced/nested members,
qualified image variants and negative offset/conditional/union controls.
Seventeen arguments receive trusted requirements; positive executable bodies
and operands are unchanged. These are inferred contracts, not manual safety
annotations.

## Representative execution

The representative takes the current typed task, passes its embedded
`pi_lock` at byte offset 1636 to the original `_raw_spin_lock_irqsave`, reads
`prio`, and calls the original `_raw_spin_unlock_irqrestore` with the saved
flags. Its source helper then XORs the supplied scalar input with that value.
The lock pair, flags and source layout are retained. The caller obtains the
current task through the existing typed helper, rather than a cast of an
untyped buffer. This is a synthetic valid caller, not a repaired BusyBox
closure or an all-caller proof.

The before caller rejects `fixed memory cannot erase typed write authority`: its
old fixed-memory parameter description cannot receive the typed current task.
The callee is not checked after that stop, and the object is never executed.
The after callee is checked independently against its trusted task contract;
2,048 deterministic input/result records match a **separate native Linux KVM
run** of the same C member access and balanced lock pair. Both guests have four
CPUs. No native registration, kernel semantics, budget or KOperation changes.
The bounded execution comparison checks these cases; it is not a proof of
all execution contexts or the remaining field lifetimes.

## Reproduction and evidence

Raw commands, before/after compiler sources, derived objects, authority tables,
KVM serial logs and output archives are compressed under
`results/u-embedded-native-arguments-20261014/`. The paired type compiler uses
WK's `53fbc6b67172ac8e21c537fae2f75a5472bf964f` source snapshot, with the
committed forwarding header saved as `forwarded_trusted_arguments.h-head-before.gz`
as its baseline. The after compiler changes that header only; no dirty shared
compiler source is mixed into the comparison. Other lowering plugins use
WK's 112157Z recipe. `identity.json.gz` records each actual compiler hash.

The matching scoped/representative image SHA256 is
`a73b8f5c94b9819d3da3e0698602fac1a2858e66584306434685fed5c43e40c6`;
native oracle image is
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
The group guest has 4096 MiB; fixture guests have 1024 MiB. Canonical IR, BTF
and images are referenced in place. [prepare.py](prepare.py) restores only the
26 previously selected prefixes; [scope.py](scope.py) performs their paired
load-only check. [fixture.cpp](fixture.cpp) preserves the source task debug
layout and exact native declarations, [fixture.py](fixture.py) launches
separate guests, and [report.py](report.py) checks the complete extract and
all differential records.

Initial attempts are retained separately: a mutable image path did not match
the native declaration IDs and produced no changed objects; it was replaced
by the retained actual WK image before the paired run. Fixture preparation
first lacked retained parameter debug records. Input-map attempts correctly
hit component ownership checks; a non-component attempt correctly rejected
the native call. The final fixture uses the existing syscall scalar context
and component flag, retaining both checks. Failed attempts establish no
execution or admission credit.

Latest allocator stops: `pcpu_next_md_free_region` rejects a **scalar memory
access** (V); `pcpu_chunk_refresh_hint` now reaches a **native argument pointee
must be scalar or a scalar-only struct** stop (V). Neither newly admits here.
Older nullable-metadata receipts do not replace these current causes.

**Manual safety annotations added: 0; production total: 1.** Whole-image and
newer matching-image acceptance remain WK's work.
