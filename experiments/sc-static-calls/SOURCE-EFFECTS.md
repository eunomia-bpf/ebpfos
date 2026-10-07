# Callback source effects

On the saved canonical BusyBox linked IR and BTF, source argument effects
close **19 additional indirect call sites**, bringing the closed,
prototype-compatible total from 4 to 23 of 3,468. These are private helper
parameters supplied by their direct source callers. All 1,541 nominal
callback fields remain open.

The C++ analysis follows actual arguments into private, non-address-taken
helpers and follows defined return values with the arguments at that call.
Constant select conditions use only their selected arm. Externally supplied
and address-taken helper parameters remain open. Recursion, unavailable
bodies and analysis limits retain an unresolved flow.

For static-call updates and tracepoint registrations, the analysis expands
private caller contexts and keeps the destination and callback paired.
A compiler control supplies two keys and two tracepoints through shared
private wrappers: each retains only its own target. Another control returns
callbacks from a selector called with different constants; the two bindings
retain their separate targets. This exercises source-effect discovery,
without claiming stock admission of Linux's registration implementation.

Canonical static-call discovery still finds 374 bindings and 104 lexical
update sites. It records 1,977 contextual update effects. Known target sets
are unchanged from the typed-field discovery. All static-call sets remain
open, including the two unassociated BPF dispatcher update sites and dynamic
tracepoint registration effects. The corrected static-call closure result
remains [53 functions leaving unavailable bodies](MEASUREMENT.md).

Raw evidence is under `results/sc-source-effects-20261007/`:
`discovery-final.json`, `indirect-final.json`, `new-closed-sites.json`, and
`static-controls-final.log`. [Indirect discovery](INDIRECT.md) records every
call's source location, nominal field or value flow, target compatibility,
and outstanding obligations. Discovery passes LLVM verification and does
not mutate the module; this is compiler analysis, not admission evidence.

The C++ lowering resolves 17 of the 19 newly closed calls, for 21 lowered
sites in total and 3,447 remaining indirect sites. It encodes 14 private
callback parameters and records their producer/reader dependencies in the
typed parameter binding table. The two closed calls still left unresolved
use their callback through unsupported additional operations; discovery of
a finite set does not make those representation changes safe.

Using M2's existing closure analysis with the same frozen admission input,
**8 configured functions leave the indirect-call barrier**: 7 next reach an
unavailable body in a known target's closure, and 1 has a closed direct graph
awaiting compilation/admission. The frozen headline remains 73/21,462
(0.3401%); the compiler transformation supplies no admission evidence.
The cumulative [indirect-call measurement](INDIRECT-MEASUREMENT.md) includes
the original four sites. Raw incremental comparison:
`results/sc-source-effects-20261007/measurement/measurement.json`;
cumulative comparison: `measurement-total/measurement.json` in the same run.
