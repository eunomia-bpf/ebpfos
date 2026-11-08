# Reference counts

Status: ownership/lifetime design remains a draft. The private numeric
counter subset is tested on five complete source bodies below;
it does not implement acquire/release ownership tracking.

## Verifier-native representation

Get creates a reference to the exact object; increment-unless-zero creates
none on failure. Put consumes that reference and runs the source last-put
destructor. Existing stock acquire/nullable/release contracts describe
those obligations, not an implemented replacement for the compiled counter
and destructor closure. Each get has its own verifier reference identity,
even if two gets refer to the same allocation.

Preserve saturation, resurrection restrictions and memory barriers. An
atomic add alone does not implement Linux refcounts. Stock BPF-object
refcounts apply to their supported layouts, not every Linux counter.
An RCU lookup stays RCU-protected until a genuine get succeeds.

## Compiler and runtime

C++ analysis preserves the actual counter protocol and success/failure CFG,
threads acquired values through uses, puts, returns and publication, and
links cross-function pairs into one verified closure when necessary.
Unannotated pointer returns do not prove acquisition; a cast cannot create
it. A supported ownership handoff is needed across verified export boundaries.

The owning component implements get, put and destruction as compiled code.
The compiled runtime preserves context and reclamation order. Hardware
atomics/barriers use single-opcode KOperations where BPF has no form.
No counter/destructor callee may be omitted from the compiled closure.

## Soundness and limits

Each success performs one source get and creates one obligation. Failure
creates none. Each put decrements once and performs source-equal last-put
cleanup, invalidating aliases to that reference. Releasing one reference
must not invalidate another independently held lifetime. Borrows never
manufacture owned references. Return/publication transfers the existing
count without an extra get/put. Sleeping destruction needs sleepable context.

Verifier obligation counts are not the object's numeric counter. Source
uniqueness tests still require their original synchronization. Arbitrary
counter layouts, stock-compatible compiled acquire producers, RCU escape,
saturation, deferred cleanup and ownership handoff remain unresolved.

## Closure pilots

`__get_file_rcu`, `get_task_exe_file` and `put_pid` are candidates with their
complete get/put/destructor callers. An owning `put_pid` argument must come
from a verified acquisition. File-get retries must release rejected
candidates. Construct resources through closure exports, admit the entire
closure and compare success/failure, reference state and destruction in
four-vCPU KVM with a separate native oracle. Include double-put, leak and
use-after-put rejection diagnostics. Stress cannot prove every race.
No complete ownership closure admission/execution is claimed.
The ownership-producing/get/put/destructor closure described above remains
unproven; the narrower counter experiment below does not discharge it.
Historical evidence: [history](../2026-10-06-effect-idiom-transitional-notes.md).

## Private counter protocol subset

The configured source `__file_ref_put` has one direct callee,
`__file_ref_put_badval`. The complete bodies implement a locked compare-and-
exchange from `FILE_REF_NOREF` to `FILE_REF_DEAD`, its success result and
acquire compiler barrier, plus the saturation/dead-zone recovery store.
Neither body allocates, destroys or publishes a file object. The canonical
configuration has `CONFIG_BUG=n`; its warning is already absent from the
input IR, rather than deleted by this test.

A verified fixture caller owns a private, naturally aligned, full-layout
`file_ref_t` counter for the entire call. Both source bodies verify as static
subprograms in that caller context. The existing C++ section pass removes
`.smp_locks` metadata, and the MC lifter emits the atomic compare-and-exchange
and its flags as LLVM IR; no instruction-level lifter changes are needed.
The write analysis records `refcnt.counter`, retaining the CAS and volatile
recovery store. Stock pointer, alignment and atomic-access checks still apply.
The separately run native oracle keeps the original x86 instruction.

The fixture provides observations at valid, saturation, released/dead and
no-reference boundaries, including matching and mismatching CAS values.
It compares the actual return, resulting counter and surrounding guard
words. This tests the numeric protocol, including recovery from imbalanced
inputs; it does not establish that a caller owns a reference for every input.
Independent observations exercise both CAS outcomes without claiming an
SMP schedule. No guarded allocator, file teardown, RCU reuse, preemption
scope, race coverage or alias invalidation follows from a private counter.

The soundness boundary is therefore precise: the original source closure
operates on a live bounded allocation, and every source memory operation is
checked. A successful numeric CAS is **not** relabelled as a verifier-owned
reference. General reference acquisition/release and destruction still need
the compiled producer and ownership handoff described above.

Result: **two compiled / two admitted / two running**, 1,024 paired cases,
zero differences in separate four-vCPU KVM guests. The object retains three
JIT subprograms (fixture plus both source bodies), and the verifier processes
182 instructions under its unchanged budget.
[Result and reproduction](../../archive/experiments/u-imports/COUNTER-CLOSURES.md).

The additional 32-bit subset preserves the source `refcount_dec_if_one`
one-to-zero CAS, its success result and the source release ordering, plus
`refcount_warn_saturate`'s volatile saturation store. The configured
`CONFIG_BUG=n` IR has already removed warning output and the event switch;
the compiler pass does not erase them. These two leaf bodies have no external
source dependency. A private, live, aligned `refcount_t` belongs to the
compiled fixture caller; static subprogram checking follows that pointer.
The existing section/MC passes lift the original locked 32-bit CAS, and the
write analysis records the exact `refs.counter` field without granting
ownership. This source counter protocol neither constructs an owned object
nor tests a last-put destructor.

Separate four-vCPU native/BPF KVM arms compare both CAS outcomes, saturation,
counter post-state and guards on 1,024 paired inputs. The loaded program's
BTF function records, rather than an input object or JIT count alone, record
which source bodies were admitted. Rejected optional BTF cannot qualify as a
typed closure. [32-bit result and reproduction](../../archive/experiments/u-imports/REFCOUNT32-CLOSURES.md)
records final admission and execution; general ownership remains open.

## Increment and decrement in one private caller

The original configured `refcount_inc.3570` body performs a locked 32-bit
fetch-add, then saturates on zero, a negative old count or signed overflow.
Keep the volatile saturation store. With `CONFIG_BUG=n`, warning output is
already absent in the source IR. Link it with the original `refcount_dec_if_one`
body and exercise both call orders on the same private, live counter.
Existing section/MC lowering preserves the atomic operations and source
ordering; source BTF declares all three writes to `refs.counter`. No new L1
primitive, ownership token, destructor, reference transfer or permission is
introduced. Direct parameter debug origins recover the increment's exact
source type when its LTO-renamed FUNC is absent from image BTF.

The stock verifier checks both full bodies as static subprograms in the
compiled caller's allocation context. This tests the numeric protocol:
an increment followed by a decrement is not relabelled as a verifier-owned
get/put pair. Invalid numeric states deliberately exercise source saturation
behavior; they do not represent valid references to a live kernel object.

Both bodies compile, pass fresh canonical stock admission and run in separate
four-vCPU native/BPF guests on 1,024 identical pairs. Observe initial,
intermediate and final counts, the actual decrement result, both guards and
padding. An independent formula checks 171 distinct initial counts, four
successful one-to-zero decrements and 526 saturated final states. Preserve the
atomic instructions and every source branch; no contention loop is elided.
General get-unless-zero retry bounds, concurrency, ownership and last-put
destruction remain open.
[Result](../../archive/experiments/u-imports/REFCOUNT-INC-CLOSURES.md).
