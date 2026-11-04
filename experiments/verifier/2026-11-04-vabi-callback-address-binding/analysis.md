# Source-matched callable address bindings

## Question and generic repair

A direct C callback can already have a complete source declaration and an
identical FUNC/FUNC_PROTO in the actual image, while lying outside an explicit
NativeSet import list. Packaging previously converted its address to a
const-void scalar relocation before the later compiler could retain that
callable identity. A consumer's cast cannot reconstruct the lost proof.

Extend the existing compiler import matcher rather than adding a second
matcher. It checks the actual named image FUNC, the complete source signature,
physical widths, ordinary C calling convention/address space and ABI attributes.
The existing function-address importer invokes it for an unbound pointer-address
use before conversion. Only an exact successful match receives the existing
native entry descriptor and ordinary function relocation. Explicit integer
addresses retain the scalar form; unavailable or incompatible declarations
continue through normal compiler/verifier handling. Existing import annotations
retain the literal Native symbol identity.

This grants no target set for mutable fields, nonnull field invariant, lifetime,
field permission, provider effect or Native memory contract. Actual BTF argument
checks, typed stores, Native effect checks and publication checks remain.
No runtime instruction or wrapper is added, and no function changes tier to
make this class shrink. The rule applies to every qualifying declaration and
binding use automatically; no function name or production annotation selects it.

## Setup and scope

The paired packaging tools capture committed main 059472d5e0, use the same
published code generator from the preceding C step, and share the retained
count-protocol kernel/BTF and its recorded common working overlay. No kernel
change/link or whole Native49/image build ran. No tools.eval measure ran.

E9 ran first: the fixed 250 sample plus 25 extra records, 271 configured loads
per arm and four absent extras. Then the complete fixed C310 selection ran:
212 original unsized-callback roots and 98 original callx roots, 620 loads.
Each arm repackages the retained pre-address-conversion IR through the existing
packager and original provider arguments. A replay of final load.bc alone
cannot test a repair before its address identity was discarded.

This is a matched comparison of fresh packaging, not a comparison against
different historical final-load objects. The recipe retains every root and
its existing dependencies. It adds no traversal of callback targets through
callee chains. VERIFY retains Native effects/contracts; VPOINTER retains
general pointer/global producers. No such implementation, T or variadic path
was edited. Later main commits changed the Native producer and its tests;
the packager/address matcher/code generator paths used here had no intervening
committed changes before publication.

## Results and next rejection

| Measurement | Before | After |
|---|---:|---:|
| C310 callx target first refusals | 71 | 70 |
| C310 Native-contract first refusals | 120 | 121 |
| C310 verified | 7/310 | 7/310 |
| C310 trusted | 268 | 268 |
| C310 pipeline_bug | 35 | 35 |
| E9 sample verified | 3/250 | 3/250 |
| E9 sample trusted | 211 | 211 |
| E9 sample pipeline_bug | 36 | 36 |
| Focused callback control admissions | 8/20 | 9/20 |

**Newly verified canonical functions: 0. Lost verified functions: 0.**

irq_create_affinity_masks clears the callx target refusal. The exact source
default_calc_sets declaration now retains its matching Native callable binding,
alongside the original optional field test and selected call. Its next first
rejection is **native function __kmalloc_noprof requires a complete memory
contract**. It stays trusted. That successor belongs to VERIFY and was neither
repaired nor assumed away; later barriers are unknown.

All other canonical first causes are unchanged. E9's sample barrier counts
are identical between arms. All 310 C310 executable-section sets are identical;
282 whole objects are identical. All 271 emitted E9 executable-section sets
are identical; 259 whole objects are identical. The remaining object changes
describe binding/relocation metadata. Four absent E9 extras retain their
unavailable status. These are scoped replay results, not a whole-image
verified-share or milestone claim.

## Focused validation

The registered host packaging test passes (1 test, 37.92 seconds), including
the extended 23-control import harness and its existing production packaging
checks. It covers exact and flavored names, source/BTF mismatches, missing
image/declaration data, incompatible conventions/widths, existing descriptors,
typed aliases and explicit integer addresses. No host pytest item was added.

The existing callable KVM check passes for both packaging arms: 20 control
loads each, with admissions 8 -> 9. Four new cases omit manual NativeSet
selection: a matching callback, an incompatible callback prototype, a code-byte
read, and an explicit integer address. Only the genuine matching callback
gains admission; the other outcomes remain unchanged. Existing field-store,
nullable, stack and incompatible-type controls remain. Two additional records
per arm verify malformed-object rejection followed by a successful ordinary
load. Total: 40 control loads plus four continuation records, including two
intentional malformed-object failures.

These are load checks. No Native callback execution or complete runtime
publication is claimed. Both final focused tests pass (82.81 and 20.76 seconds).
Initial harness construction/collection errors were corrected before these
passing runs. A remote shell disconnect did not kill the host test or replay;
their original jobs were followed to completion without duplicate writers.

## Cleanup and decision

No own superseded unreferenced scratch or running job existed at turn start.
All jobs completed before cleanup. Exact-byte hardlink deduplication preserves
1119 named immutable input paths and reclaims 437739520 allocated bytes.
Deleting finished own scratch reclaims 110739456 allocated bytes.
**Total reclaimed this turn: 548478976 allocated bytes.**
No peer scratch or named historical input was removed; own scratch is gone.

Land this composing repair because the canonical target first-rejection count
fell. Continue direct C binding/context protocols from the remaining 70
callx refusals; the allocator Native successor stays with VERIFY. Keep T and
variadic work stopped. Required callback-field provenance, construction and
publication evidence must be derived automatically rather than inferred from
consumer use or erased casts.
