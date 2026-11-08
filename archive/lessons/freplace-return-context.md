# A replacement helper inherited an enclosing entry's return restriction

## What happened

The [active helper prototype](../experiments/proto/archive/runtime/active-helper-rebind/README.md)
on Linux 7.1.8 #63 admitted a global BPF helper returning a nonzero 64-bit
scalar but refused its `freplace` extension with `-22`. The extension processed
six instructions; at EXIT its R0 range was 8589934592–12884901887, while the
verifier required `[0, 0]`. Raw:
`results/proto-active-helper-rebind-20261011-01/compiled/extension-verifier.log.gz`;
[admission extract](../experiments/proto/archive/runtime/active-helper-rebind/admission.csv).
The extension never executed in that attempt.

## Root cause

The fixture assumed the replaceable helper's scalar prototype alone determined
the extension's return permission. The observed image also imposed the target
program's raw-tracepoint return rule. This is a defined nonzero scalar rejected
by context, distinct from an unreadable return register or a returned stack
pointer. It does not establish that every program type or Linux version has
this restriction.

## Options and trade-offs

For this diagnostic, both helpers return zero and write the full result to a
shared field. The unchanged verifier then admits the extension after eight
processed instructions, and the final separate native/compiled KVM matrices
match. That changes the fixture's result channel and introduces shared storage;
it measures neither an overhead advantage nor a generic Linux function lowering.
Arbitrary source return values still need a compatible entry/call ABI and
semantic preservation. Weakening the verifier's return check would conceal
the real contract and is prohibited.

## Decision and rule location

[Design P3/P4/P5](../../docs/design.md#required-properties) and
[AGENTS.md](../../AGENTS.md#safety-invariant) own admission, source equality and
replacement. Only the prototype changes; no product rule or kernel patch follows.

## Notice it early

Admit the extension separately before claiming the original helper's admission
covers it. Record the enclosing program type and exact R0 refusal.

## Concurrent return-channel recurrence, 2026-10-13

A singleton result field is also insufficient when two admitted command calls
return concurrently. In the [allocator runtime differential](../archive/experiments/rt-component-runtime/racing-arrivals-analysis.md),
each producer's actual compiled arrival operation returns a distinct positive
ticket. Restoring an atomic shared result field leaves one common reply, so at
least one caller receives a ticket belonging to another record. Atomic stores
avoid a native C data race but do not provide per-caller reply identity.

Separate native/eBPF KVM diagnostics
`results/rt-racing-response-20261013-01/` demonstrate the ambiguous reply;
`results/rt-racing-response-20261013-02/` also execute the corresponding stale
claim. Both guests refuse it with `-ESTALE`, leave that input waiting and create
no reservation for it. These intentional diagnostic exits do not establish a
completed workload. The product ticket check already protected ownership; the
compiled command boundary needed a reply channel for each caller.

The corrected C entry writes its reply into the command's private syscall test
context, which the existing stock interface returns to that caller. Observation
of shared storage follows joining both producers. The complete pair finishes
168 inputs/336 original calls with no unexpected failures. No new kernel rule
or native dispatch mechanism is introduced; the historical shared-field repair
above remains scoped to its single-caller prototype.

## Related lessons

[Defined return register](probe-defined-return-register.md),
[Void subprogram return](void-subprogram-return-register.md).

## The independent owners repeated the shared-reply bug, October 13

The [RT owner-reply analysis/18 CSVs](../archive/experiments/rt-component-runtime/owner-replies-analysis.md)
finds the same return-channel problem in both independent owners. A reservation
releases its writer and publishes a positive ticket, then pauses. A second
caller receives an occupied-entry error and overwrites the shared reply. In
separate native/eBPF KVM, the first caller then receives that error in all
sixteen interleavings even though its pending frame remains owned and blocks
drain. Writer exclusion protects the record; it does not identify a reply
read after release. Raw: `results/rt-owner-replies-legacy-20261013-01/`.

The C entry now writes its caller's private request context; both adapters
consume that reply. The fixed pair retains all sixteen tickets and completes
the unexecuted preludes using them. The legacy diagnostic explicitly observes
the test record to clean up; that cleanup is not a repair or a normal recovery
path. Source input and full object state stay unchanged, and each workflow
finishes 153 inputs/354 original calls. The fixed pair and fresh regression are
`results/rt-owner-replies-20261013-01/` and
`results/rt-owner-replies-regression-20261013-01/`; 148 comparisons pass. The
request interface grows to 32 bytes, while owned-state layout is retained.
This repeats the existing private-context decision and adds no verifier rule,
native dispatch mechanism or live Linux caller-closure claim.
