# Reference counts

Status: end-state draft; no complete closure proof.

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
No complete closure admission/execution is claimed.
Historical evidence: [history](../history/2026-10-06-effect-idiom-transitional-notes.md).
