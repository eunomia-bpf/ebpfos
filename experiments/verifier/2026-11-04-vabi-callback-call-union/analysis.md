# Mandatory callbacks through source call unions

## Question and generic repair

A source probe of C310 found an uncovered input requirement in task_call_func:
every returning path calls the exact incoming callback, at different sites.
The preceding rule required one call instruction to dominate every return.
That is sufficient but misses a union of mandatory source calls.

Reuse the finite CFG proof already used for count-dependent callback inputs.
With no count domain, visit all original successors; track (block,called),
reject a reachable return with no call and require a reachable return.
Loops converge through the same finite state set, without a source loop cap
or arbitrary work limit. Conditional count pruning remains unchanged.

The exact original callable type, plain C call uses, qualifiers/address
spaces, escape/NULL-observation exclusions, explicit roles and ordinary caller
checks remain. The compiler emits a checked BTF input requirement, never an
LLVM nonnull optimizer promise or runtime instruction. It grants no callback
target set, writer permission, lifetime, Native effect or publication proof.

This is C direct scope only. No callback targets are chased through callee
chains. The implementation backlog and landed VERIFY/VPOINTER changes were
checked; no Native effect, general pointer producer or field-binding module
was changed. T is finished and variadic work remains stopped.

## Setup

Paired fresh frontends share a committed-main 5ca99202e0 SDK and modified LLVM
18 backend. The baseline restores the preceding captured header; the
candidate uses this shared CFG proof. Preprocessed inputs, actual link
commands and recipes remain under
/workspaces/vabi-inputs/callback-call-union-2026-11-04.

Both arms use the retained count-protocol kernel associated with published
kernel 0b258056c, its BTF/config and recorded common working overlay. No
kernel change/link, fresh whole Native49 build, full make test or tools.eval
measure ran. Native49 objects and source load IR remain fixed.

E9 ran first: 250 sample roots plus 25 extra records, 271 configured load
attempts per arm, four absent extras. Its inherited capability labels remain
plan labels, not full C delivery. Then C310 freshly emits and offers 212
original unsized-callback plus 98 original callx roots per arm: 620 canonical
attempts. The config and CSVs link recipes and raw receipts under
results/vabi-callback-call-union-2026-11-04.

## Results: focused progress, canonical barrier unchanged

| Comparison | Before | After |
|---|---:|---:|
| C310 callx target first refusals | 71 | 71 |
| C310 data-trust first refusals | 0 | 0 |
| C310 Native-contract first refusals | 120 | 120 |
| C310 verified | 7/310 | 7/310 |
| C310 trusted | 268 | 268 |
| C310 pipeline_bug | 35 | 35 |
| E9 sample verified | 3/250 | 3/250 |
| E9 sample trusted | 211 | 211 |
| E9 sample pipeline_bug | 36 | 36 |
| Focused compiled-call admissions | 22/60 | 25/60 |

**Newly verified canonical functions: 0. Lost verified functions: 0.**
No current canonical target-rejection count falls. The source-derivation
gap and focused load admissions must not be reported as a canonical gain.

Only task_call_func changes metadata: argument 1 gains the required callback
nonnull contract, and argument 0 retains its exact trusted task record through
the now-recognized callback data protocol. Both arms still first reject:
**native function _raw_spin_lock_irqsave requires a complete memory contract**.
It remains trusted. That Native successor belongs to VERIFY and was not
repaired or assumed away; later callback/context barriers remain unknown.

All 310 executable-section sets are identical, and 309 whole objects are
identical. E9's 275 emission records have byte-identical objects and unchanged
sample barrier counts. This is a composing source-input repair with a real
focused admission result, not evidence that the remaining C class closed.

## Focused validation

The existing host harness passes **118 controls**, preserving instructions,
explicit contracts and idempotence. Added cases cover separate returning
branches, a shared return, a missing-call branch, an unreachable return and
loops. No pytest item was added.

The existing required-callback KVM check passes **120 loads**, 60 per arm.
The new original helper calls keep the source callback sites on distinct
branches through real production compilation. Three callers with a genuine
typed Native callback and zero/nonzero/unknown branch selectors are admitted
only after the repair. NULL callbacks, scalar data addresses and incompatible
prototypes remain negative. The original optional callback path retains its
count protocol, and an explicit declaration remains rejected rather than
being overwritten.

All 60 focused executable-section sets are identical. Nine accepted
callback-NULL zero-count controls execute 256 inputs each: **2304 results
zero**, with no Native callback invoked. New mandatory-callback controls are
load-only. These are focused BPF load/execution checks, not Native callback
execution, Native entry publication or canonical admission gains. The final
focused KVM run passes in 22.37 seconds.

An initial focused assertion expected the explicit nullable declaration to
fail at callx. Both arms instead rejected its existing invalid tag combination
at the caller. All admission expectations already matched. The assertion now
checks the actual earlier rejection; compiler/verifier behavior was unchanged.
Initial and final traces are retained separately.

## Resource cleanup and decision

Memory preflights guarded guests and only one own guest ran at a time. No
whole-kernel job ran. All replay jobs finished before final cleanup.

There was no superseded unreferenced own scratch at turn start. Removing the
finished diagnostic scratch reclaimed 3526656 allocated bytes. Exact-byte
hardlink deduplication preserved named inputs and reclaimed 345378816 allocated
bytes across 953 paths. Removing final replay scratch reclaimed 27791360
allocated bytes. **Total this turn: 376696832 allocated bytes reclaimed.**
No peer scratch or named historical input was removed. Retained VABI inputs
use 12040482816 allocated bytes by du, below 15 GB. No own replay job or
scratch remains.

The current canonical first-rejection count has stopped falling. After this
landed step, switch away from callback-input refinements to the remaining
direct callback binding/context protocols, checking workstream ownership again.
Keep the Native successor with VERIFY. Do not infer callable provenance from
an erased cast, nonnull fields from consumer use, or target safety from this
input proof; no ordinary-path checks or wrappers were introduced.
