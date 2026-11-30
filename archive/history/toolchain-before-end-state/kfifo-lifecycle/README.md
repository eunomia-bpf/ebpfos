# Three source-derived kfifo methods in one program

This experiment combines LLVM closures extracted from unchanged Linux
`kernel/lib/kfifo.c`: `__kfifo_init`, `__kfifo_in`, and `__kfifo_out`.
The experiment-only compiler steps lower the observed x86 `bsrq` to `ctlz`
for init and expand dynamic `llvm.memcpy` for in/out. LLVM links and inlines
the three methods into one BPF entry. The original modes keep the FIFO and
buffers on the entry's stack. The later map-carrier modes place byte buffers
in an ARRAY map value, but reset them on each call. There is no persistent
object, migration or live handoff.

Run either case:

```sh
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dynamic-<run> dynamic
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-fixed16-<run> fixed16
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch-<run> dispatch
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch32-<run> dispatch32
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch64-<run> dispatch64
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch128-<run> dispatch128
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch256-<run> dispatch256
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch256map-<run> dispatch256map
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch32mapmove-<run> dispatch32mapmove
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch64mapmove-<run> dispatch64mapmove
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch128mapmove-<run> dispatch128mapmove
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch256mapmove-<run> dispatch256mapmove
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch128mapshared-<run> dispatch128mapshared
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch128maploop-<run> dispatch128maploop
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16-<run> persistent16
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16full-<run> persistent16full
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16fulldec-<run> persistent16fulldec
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16unit-<run> persistent16unit
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16split-<run> persistent16split
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16reload-<run> persistent16reload
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16migrate-<run> persistent16migrate
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16migratev2-<run> persistent16migratev2
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16migratelayout-<run> persistent16migratelayout
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16migratequeue-<run> persistent16migratequeue results/kfifo-lifecycle-persistent16migratelayout-20261003
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16migrateauto-<run> persistent16migrateauto results/kfifo-lifecycle-persistent16migratelayout-20261003
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16migraterename-<run> persistent16migraterename results/kfifo-lifecycle-persistent16migratelayout-20261003
sh archive/experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-persistent16migratesemantic-<run> persistent16migratesemantic results/kfifo-lifecycle-persistent16migratelayout-20261003
```

The dynamic case accepts FIFO sizes 2–16 from the request. Its optimized
entry retains `llvm.ctlz.i64`, but in the four-vCPU KVM run at
`results/kfifo-lifecycle-dynamic-20261002/` the stock verifier rejected a
byte read at the end of a 16-byte stack buffer: `invalid read from stack
R6 off=0 size=1` after 13,222 processed instructions. **No dynamic-size
lifecycle operation executed.**

The fixed-size control uses the same kernel image and fixes capacity at 16
before optimization. `results/kfifo-lifecycle-fixed16-20261002/` loaded and
executed ten request cases, reporting
`KFIFO_LIFECYCLE_EXEC_PASS methods=3 cases=45`. LLVM folds the init
method's bit scan for this constant size; this case shows the three-source
method build can run together, but does not execute a variable bit scan.

The `dispatch` experiment accepts every request size from 2 through 16.
Its **hand-written** entry groups sizes by `__kfifo_init`'s power-of-two
rounding rule, then calls the unchanged source methods in four constant
capacity branches (2, 4, 8, 16). Standard LLVM inlining needed a higher
cold-callsite threshold to specialize every branch; LLVM then folds each
constant-size init computation. On the same kernel
image, `results/kfifo-lifecycle-dispatch-20261002/` passed the stock
verifier and executed 45 cases: each size with zero, size-length, and
32-byte requests, with returned masks, counts and individual bytes checked.
The program section grew to 3,272 bytes, versus 840 for fixed capacity and
1,432 for the rejected ordinary dynamic-capacity entry. Those sizes are
the entry sections, not entire ELF files.

This proves finite, visible specialization can cover this small capacity
domain without changing verifier rules or BPF bytecode. It does **not**
prove an automatic specialization rule, scalability to large capacities,
or the broader Linux API: the normalization and branch list are manual
experiment glue, and all state remains stack-local for one call.

The same finite-dispatch probe also ran with 32-, 64- and 128-byte maximum
capacities in the same KVM image. Each size from 2 to the maximum was tried
with zero, size-length and twice-maximum requests. Full returned bytes were
checked inside the BPF entry, and the runner checked counts and masks.

| Maximum capacity | KVM cases | Entry section bytes | Result directory |
|---:|---:|---:|---|
| 16 | 45 | 3,272 | `results/kfifo-lifecycle-dispatch-20261002/` |
| 32 | 93 | 6,064 | `results/kfifo-lifecycle-dispatch32-20261002/` |
| 64 | 189 | 3,568 | `results/kfifo-lifecycle-dispatch64-20261002/` |
| 128 | 381 | 4,584 | `results/kfifo-lifecycle-dispatch128-20261002/` |

All four loaded on the stock verifier and executed. The non-monotonic
section sizes are the observed LLVM 19 outputs for these exact inputs;
they do not establish a general cost bound. The per-capacity branches and
large cold-callsite inlining threshold remain experiment choices, and this
does not address persistent state or a whole-kernel automatic planner.

At maximum capacity 256, LLVM 19.1.1 stopped **before verifier load** with
`Looks like the BPF stack limit is exceeded` for the stack-local data,
source and destination buffers. The raw IR and compiler errors are in
`results/kfifo-lifecycle-dispatch256-20261002/`; `summary.txt` records
`kvm_executed=no`. No stack or verifier limit was raised. This is the first
observed carrier boundary of this particular stack-local specialization
shape, not a proof that 256-byte FIFOs cannot be components with an owned
heap representation.

An independent 256-byte carrier probe places the three byte buffers in one
768-byte ARRAY map value and keeps the FIFO descriptor local to the call.
This changes only the data carrier; the same three source-derived methods
and finite dispatch remain. LLVM 19.1.1 turns eight of the expanded byte
copy loops back into `llvm.memmove` calls during optimization, then the BPF
backend rejects the unsupported built-in before verifier load. The raw IR
and codegen error are in
`results/kfifo-lifecycle-dispatch256map-20261002/`, with `kvm_executed=no`.
Disabling LLVM's memcpy and memmove loop idioms did not remove these calls
in a separate diagnostic IR run. This ARRAY map provides a larger buffer,
not component isolation or verification; no persistent ownership claim is
established by this negative result.

A separate generic LLVM pass lowers those dynamic `memmove` calls with
forward or backward byte loops according to pointer order. Its overlap
semantics were checked on 4,352 native IR cases before the map-carrier KVM
probe. With this pass, the same three source-derived kfifo methods and
finite size dispatch reach the stock verifier for four map capacities:

| Maximum capacity | KVM result | Entry section bytes | Result directory |
|---:|---|---:|---|
| 32 | 93 cases passed | 7,128 | `results/kfifo-lifecycle-dispatch32mapmove-20261002/` |
| 64 | 189 cases passed | 13,112 | `results/kfifo-lifecycle-dispatch64mapmove-20261002/` |
| 128 | verifier rejected after 1,000,001 processed instructions | 26,008 | `results/kfifo-lifecycle-dispatch128mapmove-20261002/` |
| 256 | verifier rejected after 1,000,001 processed instructions | 54,264 | `results/kfifo-lifecycle-dispatch256mapmove-20261002/` |

For the two passing sizes, the guest checked every returned byte and the
runner checked counts and masks. The larger modes generated BPF objects but
did not execute. The verifier's existing one-million-instruction processing
limit was not changed. In this probe, map carrier size ceases to be the
first obstacle; duplicated dispatch and copy paths become expensive to
verify. The data do not establish how an automatic planner would share
paths, preserve ownership across calls or scale to full kernel objects.
The ARRAY map supplies storage, not component isolation or verification.

Two 128-byte variants tested whether code sharing could reduce the verifier
cost. With `run_capacity` marked `noinline`, LLVM emitted a 336-byte entry
and a 6,096-byte `.text` subprogram, but the fixed experiment loader from
commit `59f89c7` rejected it **before verifier load** with
`unlinked BPF-to-BPF closure in syscall/kfifo_lifecycle`. The raw object
and guest console are in
`results/kfifo-lifecycle-dispatch128mapshared-20261002/`. This identifies a
loader closure requirement for this shape; it says nothing about verifier
acceptance of the shared subprogram.

The other variant asked Clang to preserve the buffer-fill and result-check
loops. The unroll-disable metadata survived into the final IR, but the BPF
entry bytes were identical to the ordinary 128-byte map result (SHA-256
`307002366c5408df97a2c6e131e98024de47912fef48ab15aa413eb8453306fa`).
The verifier again stopped at 1,000,001 processed instructions. Its raw
output is in `results/kfifo-lifecycle-dispatch128maploop-20261002/`.
Those two loops were not the cause of the observed code duplication in this
build.

The `persistent16` variant keeps the FIFO counters and 16-byte data,
source and destination buffers in one 64-byte ARRAY map value. Each entry
reconstructs a stack descriptor pointing to that data and calls the same
source-derived methods; the planned six guest calls initialize, write,
read, set counters near unsigned wraparound, write and read again. This
would exercise byte and counter continuity across calls, but the verifier
rejected the program **before the first call executed**. In
`results/kfifo-lifecycle-persistent16-20261002/`, it reported
`invalid access to map value, value_size=64 off=64 size=1` after 611
processed instructions in the source-method write copy loop. The log shows
the derived copy index reached 30 despite the entry's 16-byte request check
and occupancy check. No limit, buffer padding or bytecode rewrite was used
to conceal this access. Even if that bound were established, rebuilding the
descriptor by hand would still fall short of automatic complete-object
ownership.

The `persistent16full` control permits only a 16-byte write to an empty
FIFO or a 16-byte read from a full FIFO. These are real operation
preconditions, so a full copy should fit the 16-byte source and destination
arrays. The verifier still rejected the out path at map offset 64 after
2,879 processed instructions; its range for the second segment allowed one
byte too far. Using the previously checked decrementing generic copy loop
in `persistent16fulldec` also failed at offset 64, after 738 instructions.
Both raw logs are under their corresponding `results/kfifo-lifecycle-*`
directories. Neither variant executed.

The `persistent16unit` control permits one byte per write or read. It
passed the stock verifier and executed eight calls in KVM, including empty
reads and a write that advances `in` from `0xffffffff` to zero. Six direct
userspace map lookups checked persisted counters, mask, element size, and
the data bytes at ring indexes 0 and 15. Its raw log and map-check result
are in `results/kfifo-lifecycle-persistent16unit-20261002/`. This shows
cross-call state continuity for the restricted one-byte interface. It does
not establish variable-length copying, automatic descriptor ownership,
component isolation, or full-object takeover; the ARRAY map only carries
the data and scalar fields.

The `persistent16split` variant emits three separate BPF entry sections
for the source-derived `init`, `in`, and `out` methods, with the same
64-byte map value and one-byte operation contract. The guest loaded the
init program, then the second load failed with `EBUSY` and the raw kernel
message `map is exclusively owned by another BPF program`. The in and out
programs and call sequence did not execute. The object, loader output and
console are in `results/kfifo-lifecycle-persistent16split-20261003/`.
Re-running the single-entry control after the runner change passed all
eight calls and six map checks in
`results/kfifo-lifecycle-persistent16unit-20261003/`. For this component
map policy, a generated object with multiple methods needs one owning BPF
program that dispatches the methods, or a different upstreamable L1
ownership mechanism. This experiment does not establish which mechanism
would be appropriate for general objects.

The `persistent16reload` probe closed an owning program after two calls,
kept its map fd, and tried to load the same object again with that map.
The second load still failed with `EBUSY` and `map is exclusively owned by
another BPF program` in
`results/kfifo-lifecycle-persistent16reload-20261003/`. Closing the program
fd was insufficient for a same-map handoff in this setup; no replacement
call executed.

The `persistent16migrate` control instead copied all 64 bytes from the old
map into a fresh, unowned ARRAY map before loading the same BPF object a
second time. In `results/kfifo-lifecycle-persistent16migrate-20261003/`,
the four-vCPU KVM guest reported two successful loads, six calls and three
direct map checks. The second program read a byte written by the first,
then wrote and read across unsigned counter wraparound. This establishes
manual scalar-and-byte state migration after quiescing the old program.
It does not establish live concurrent handoff, automatic layout migration,
pointer relocation or complete-object takeover; the map value contains no
stored pointer, and the wrapper reconstructs the descriptor by hand.

The `persistent16migratev2` variant loads two **different** BPF objects
with the same 64-byte state layout. The second wrapper generates each new
source byte as `base + index + 1`; both objects still contain the same
source-derived `__kfifo_init/in/out` methods. After copying the first map
value to a fresh map, the second program read the first program's pending
byte, then wrote the distinguishable byte 24 and read it back across counter
wraparound. The KVM guest reported two loads, six calls and three map
checks in `results/kfifo-lifecycle-persistent16migratev2-20261003/`.
The two BPF object hashes differ and are recorded there. This establishes
sequential handoff between compatible, manually built program versions;
it does not establish automatic schema checking, pointer relocation,
atomic live replacement or concurrent state consistency.

The `persistent16migratelayout` variant changes the second program's map
value from 64 to 68 bytes by placing a generation field before the
counters. Its guest runner explicitly copies each old scalar and byte array
to the corresponding field in a new 68-byte map and sets the new field.
The second object still uses the same three source-derived methods, reads
the old pending byte, and writes the version-two byte 24 after counter
wraparound. `results/kfifo-lifecycle-persistent16migratelayout-20261003/`
records two loads, six calls and three direct map checks in KVM. The
same-layout version-two control was rerun with the modified runner and also
passed at `results/kfifo-lifecycle-persistent16migratev2-20261003b/`.
This establishes a manually specified layout transform for one tiny
pointer-free state value. It does not infer layouts or prove that a general
schema migration algorithm can preserve arbitrary Linux object invariants.

The `persistent16migratequeue` variant keeps one-byte calls but exercises
the whole queue capacity. Version one wrote 16 distinct bytes, then a
seventeenth write returned zero. After copying the 64-byte map value into a
new map, version two read all 16 bytes in order, observed an empty read,
and wrote and read its changed byte 51 at ring slot zero. The guest
reported `KFIFO_QUEUE_MIGRATE_EXEC_PASS loads=2 calls=37 map_checks=18` in
`results/kfifo-lifecycle-persistent16migratequeue-20261003/`. Userspace
checked the full ring data before migration and every drained byte after
migration. This shows a pending full queue can survive sequential handoff
between these manually compatible versions. It still uses one-byte
operations, hand-built descriptors and a quiescent userspace copy, so it
does not resolve the verifier rejection for variable-length source methods
or prove live takeover.

During this run, the shared `.build/m3-nullblk-x86_64` directory had been
rebuilt with GCC, so a fresh Clang source closure could not be extracted
from its Kbuild command. The optional fifth argument to `run-kvm.sh`
instead copied the previously recorded Clang-derived method IR and pass
artifact from the named result directory. `source-methods.txt` in the new
result records that input; the new wrapper, BPF objects and KVM execution
were generated and run for this variant.

The `persistent16migrateauto` variant replaces the handwritten field copy
with an experiment-only generator. It runs `pahole` on the two freshly
built BPF objects' DWARF, matches same-named scalar and byte-array fields
with identical shapes, and emits a C copy table. For this 64-to-68-byte
change it found seven matching fields; `generation=2` was supplied
explicitly as the only new-field initializer. The generated plan and header
are in `results/kfifo-lifecycle-persistent16migrateauto-20261003/`.
The same two-version KVM sequence passed with two loads, six calls and
three map checks. Omitting the initializer caused plan generation to fail
with `new field has no initializer: generation`, recorded in
`missing-init.log`. Both objects contained DWARF for `state_value`; their
BTF sections did not expose this local experiment type to `pahole`.
This establishes automatic **flat field-offset mapping** for one
pointer-free value, not automatic ownership, pointer relocation, semantic
compatibility, or a general safe migration algorithm. The generator rejects
missing or shape-changed fields rather than inventing a conversion.

A negative control exposed a parser bug: the first generator version read
four scalar members of `struct __kfifo` and silently skipped its fifth,
`void *data`, yet emitted a plan. The generator now requires every DWARF
member to be recognized and restricts this experiment to `u32` and
`unsigned char` fields. It rejects `__kfifo` with `unsupported member
layout`, recorded in `pointer-reject.log` under the automatic-migration
result. The flat-state KVM sequence passed again with the corrected
generator at
`results/kfifo-lifecycle-persistent16migrateauto-validated-20261003/`.
No pointer-containing object migration is claimed.
An experiment-only generator for rebuilding the ephemeral `__kfifo`
descriptor from this map state is documented in
`archive/experiments/kfifo-descriptor-binding/README.md`.

The `persistent16migraterename` variant renames and reorders the two
counter fields in version two: old `in@0` maps to `produced@8`, and old
`out@4` maps to `consumed@4`. Two explicit `--rename` inputs express those
semantic correspondences; the generator derives all field sizes and
offsets from each BPF object's DWARF. The generated JSON plan is in
`results/kfifo-lifecycle-persistent16migraterename-20261003/`.
The two-version KVM sequence passed with two loads, six calls and three
map checks. Omitting the rename inputs failed plan generation with `old
field has no destination: in -> in`, recorded in `missing-rename.log`.
The earlier same-name automatic case also passed after this change at
`results/kfifo-lifecycle-persistent16migrateauto-postrename-20261003/`.
Field names are not proof of semantic equivalence; this experiment
requires the rename meanings to be supplied, and still handles only the
flat pointer-free value.

The `persistent16migratesemantic` negative control keeps the same version-two
field names, sizes and offsets as the successful automatic layout case,
but intentionally interprets `in` as `out` and `out` as `in` in the new
wrapper. The generator still produced a seven-field structural plan and
initialized `generation`. Both programs loaded in KVM; after migrating a
pending byte, the new entry's occupancy invariant returned `-3` before
calling the source-derived out method. Direct map checks confirmed the
copied counters and byte were present. The raw result is in
`results/kfifo-lifecycle-persistent16migratesemantic-20261003/` with
`KFIFO_RELOAD_SEMANTIC_COLLISION_DETECTED loads=2 calls=3 map_checks=2`.
The intentionally invalid version did not complete a read. Identical
field layouts cannot establish semantic compatibility; an automatic
migration planner needs object invariants and behavior oracles in addition
to a byte-copy plan.

The guest loader was copied from commit `59f89c7` into each untracked
result directory to avoid concurrent edits in the shared checkout. Each
result contains the IR stages, compiler output, full verifier or execution
console, object and image hashes. The entry is hand-written experiment
glue, so neither result is automatic complete-object componentization.
