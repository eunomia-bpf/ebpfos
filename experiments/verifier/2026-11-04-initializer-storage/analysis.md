# Original initializer slots and compatible native CUs

Question: can original source binding points identify the remaining anonymous
objects without selecting native addresses by their contents?

A named C pointer-array declaration supplies an exact allocation, layout and
initializer slot. The binder uses that same slot in the linked native ELF,
then validates the complete table and constant pointees. Every original
source initializer referring to the target must be modeled and agree; unknown
referrers, conflicting slots, bounds, address spaces or source claims reject.
The table supplies a link-time binding point, not a claim about live mutable
pointer cells, and emits the existing symbol relocation rather than a numeric
runtime address. No runtime checks or memory permissions are added.

When original CU membership is unavailable, every compatible native CU must
agree on its complete location set before origin intersection. Known unrelated
types can be excluded by source type; missing type or unresolved compatible
locations still block binding. Two same-valued physical objects remain
ambiguous. The prior exact-CU and origin-only paths remain available.

## Setup and results

The matched 28-root G regression set reuses the Native49 original inputs,
native ELF, stock production loader and pinned rung-1 kernel named in
config.json. Only the two consumers of the changed binding header were
rebuilt in the frozen SDK. The initial table-only arm retained 3 failures;
adding compatible-CU convergence produced the final result below.

| Result | Before | After |
| --- | ---: | ---: |
| Original/native storage load failures | 3 | 2 |
| Trusted loads | 25 | 26 |
| Verified functions in these 28 roots | 0 | 0 |

`tsx_parse_cmdline` clears storage binding and next fails the verifier's
complete native memory-contract requirement for `strcmp`. `trace_set_options`
clears its original option-table string binding and next fails on
`.str.17.22309` (`no`), whose compatible native origin has an unresolved
location. `entry_prepare` still lacks a matching native DWARF origin for its
newer source string. The previous 25 trusted roots retain their tiers and
next diagnostics. No function is promoted to native.

## Validation and limits

The existing focused named-alias test includes the host binder assertions and
a KVM differential execution control. New controls swap original initializer
slots, add an unmodeled source referrer, remove original CU membership, assert
a wrong known CU and retain separate same-valued native allocations. Existing
unknown native/source type and duplicate-origin refusal controls remain.
The execution control uses independent map-backed storage and does not prove
in-place reads of native Linux objects. The production replay records actual
load and verifier decisions; it does not execute the Linux root functions.

This is a bounded G regression result, not the 250-function E9 sample or a
whole-class verified-share estimate. E9 and the stopped VERIFY ablation were
not run, extended or repeated. The remaining slow G evidence gaps are deferred
to prioritize the coordinator's 49 parameter-contract origins. The focused test passed in 118.09 seconds with the existing pytest marker
warning; the map-backed differential control made 4096 comparisons with zero
errors. Cleanup reclaimed 49426432 allocated bytes; config.json records the
exact paths and receipts.
