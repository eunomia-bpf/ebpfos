# Preserve calls across finite loop steps

The generic C++ compiler now carries ordinary calls through pending child
steps, including caller-owned scalar output storage. Both real BusyBox caller
implementations load with their real callees on the unchanged L1 image:
`find_next_clump8` calling `_find_next_bit`, and `pcpu_chunk_refresh_hint`
calling `pcpu_next_md_free_region` and the ordinary compiled `pcpu_block_update`.
One-step and sixteen-step caller entries each receive named global checks.
**Original-function and BusyBox closure gains remain zero.** Compiled entry
completion with the original CPU, interrupt/preemption state, resources and
code epoch remains open; original source entries and their outside callers
retain their ordinary ABI. WK acceptance is pending.

WK still ranks the two child loops as overlapping blockers of 850 BusyBox
functions each, at 53/1,012 closure-complete. Its last completed sole U loss
is the clock regression, already repaired in `843027cd6`; its containing
whole-image measurement is pending. This check extracts only the two affected
callers and their real support body. It runs no whole-image batch.

## Compiler behavior

[`returning_call_steps.h`](../../tools/componentizer/idioms/returning_call_steps.h)
translates selected direct calls inside returning implementations. Each call
site gets disjoint child storage after the parent's saved values. Source
arguments are evaluated once and retain their actual types; no pointer-to-
integer encoding is added. The parent polls the independently verified child,
returns pending at a cut, and reconstructs the original integer bits or void
completion only after the child finishes. Signed results retain the source's
later sign extension. Nested selected calls use the same transformation.
Other calls keep their real compiled bodies.

The parent records its call phase before invoking the child, including the
first invocation. A child error returns status2 without committing a source
result or completion phase. The loop compiler distinguishes these protocol
returns from source returns directly, rather than removing false completion
stores afterward. A repeated completed call is idempotent. Selected recursive
call graphs, exceptional/musttail/bundled calls and incompatible prototypes
refuse.

A scalar local passed through the original child's no-capture parameters may
move into the live parent record. Both allocator call sites retain the same
two original output objects. Other escapes, aggregate and variable-sized
locals still refuse. The child's real body must use the address only for memory
and NULL tests, following defined forwarding calls conservatively; a host
pointer-identity fixture also refuses relocation. Stronger alignment promises
refuse rather than inheriting eight-byte slots. The lifetime lasts until the
logical call completes; physical helpers lose the source no-capture promise.

The allocator exposed an unnecessary pointer store: a pointer PHI used only
in its own unresumed join was demoted into persistent storage. The compiler
now keeps that PHI and its incoming-edge values in registers. It crosses no
cut and grants no new pointer authority. Actual carried pointers still need
the verifier's type, nullability, address-space and lifetime checks.

Private child non-null contracts require the shared source pointer proof at
every emitted caller. These facts become checked BTF contracts, never LLVM
optimization assumptions. An additional caller lacking proof withdraws a
previous private inference. Original Linux interfaces and the every-writer
field tables gain no inference from this selected graph. Two new private
parameter facts are observed: the allocator child's chunk argument and the
differential child's output argument. Existing source contracts are retained.
Manual annotations added **0**, repository U total **1**; new KOperations **0**.
The rule and complete context obligations live in
[constant loop counts](../../docs/idioms/constant-loop-counts.md).

## Scoped KVM checks

Every row is an actual successful load with named body and real callee checks;
FUNCINFO membership alone is not used. Limits stay at1,000,000 instructions.

| Implementation | BPF slots | Processed | States | Record bytes |
|---|---:|---:|---:|---:|
| `_find_next_bit.step` |143|177|15|56|
| `find_next_clump8.step` |211|261|21|104|
| `find_next_clump8.group` |338|388|37|104|
| `pcpu_next_md_free_region.step` |178|206|12|176|
| `pcpu_chunk_refresh_hint.step` |450|1,020|85|432|
| `pcpu_chunk_refresh_hint.group` |545|1,115|95|432|

Preparation first linked already lowered bodies with different physical
prototypes and failed before a guest. Joining the actual source bodies before
lowering fixes that mismatch. The allocator then refused escaping locals;
the no-capture call rule supplies their private lifetime. Its first KVM caller
objects lacked the real `pcpu_block_update` binding and were unmeasured at
open. Supplying that body exposed the needless pointer store, rejected as a
scalar access. All these raw failures remain. This is not a byte-identical
before/after causal pair: earlier intermediate inputs were regenerated during
repair. The final loaded inputs and compiler source are archived.

## Separate native execution

The representative fixture executes nested source loops and calls, signed and
void results, and two calls sharing one caller-local output. **2,049/2,049**
ordered results, effect counts and captured-read counts match native Linux
booted separately. The BPF run completes27,809 pending returns in34,083 entries,
including completion/idempotence and invalid-phase controls. All eleven
generated global functions verify independently at984 processed instructions
and81 states.

After one child has yielded,128 invalid child resumes return error without
source effects, false parent completion or changing its saved result/phase.
The child's record stays unchanged. The first error may update the parent's
private status temporary; subsequent error entries preserve the complete
record. Restoring only the child phase then completes with the native result.
Host controls initially demanded no change even to that status temporary;
the corrected assertions distinguish it from source state. Eight hundred
host completions and128 error resumes pass, plus1,200 existing loop controls.
An added nullable caller withdraws an inferred private contract.

The first output-pointer fixture load rejected a maybe-NULL store and executed
zero cases. The final inferred contract fixes the actual caller obligation.
A subsequent negative object supplies literal NULL to that checked helper:
L1 rejects it at29 processed instructions with `arg#2 is expected to be
non-NULL`. The rejected object never executes. The initial scalar-only
2,049-case successful run remains separate from the final output-storage run.

These are private fixture invocations. The canonical bitmap, allocator and
live BusyBox call paths do not execute; installed locking, IRQ/preemption,
reference/RCU retention and re-entry integration are untested. No runtime
completion, performance or whole-image admission claim follows.

After the final conservative local-use/alignment checks, all six scoped objects,
the positive and negative fixture objects, and both execution controllers
remain byte-identical to the tested inputs. The equality extract is retained
as `final-object-equality.json.gz`; the final scope loads were also repeated.

Raw: `results/u-returning-calls-20261012/`, compressed outputs, guest archives,
compiler-input archive and SHA256 identities. L1 image SHA256
`537ff702503673968d16bad4a5c1b271692e0a2e397764b04bde88f31aa7a9b6`;
separate native image
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
LLVM18.1.3 and the existing libbpf C API are used. The images, canonical IR
and BTF are reused in place. [CSV](returning-calls-20261012.csv),
[scoped orchestration](returning-calls-20261012.py),
[extractor](returning-calls-extract-20261012.py).
