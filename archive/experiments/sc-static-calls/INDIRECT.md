# Indirect-call discovery

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Saved canonical BusyBox `20261006-2d3e88d9f` linked IR and raw BTF; LLVM 18.1.3.

**3,468 indirect call sites in 2,196 source functions. 2,260 sites have a recovered nominal field; 23 have a closed, prototype-compatible target set.**

The C++ pass reads LLVM operands and BTF records. A field is identified by its nominal BTF record and member, through nested records/constant array offsets. All matching global initializer leaves and IR stores (including atomic writes) contribute values. Every known function is checked against the field BTF prototype and the actual call ABI. Non-field calls retain their value flow. NULL values remain distinct from function candidates.

Private helpers whose address is not taken have a closed set of direct IR callers. Their callback parameters collect the actual arguments from those callers. Call results follow the defined body’s return values using that call’s own actual arguments; constant conditions retain only their selected arm. Externally supplied or address-taken helper parameters remain open. Static-call updates and tracepoint registrations keep the destination and stored callback paired through private wrappers.

Callback field copies form explicit source-effect dependencies. Initializer/store targets, NULL and unresolved inputs propagate through those dependencies to a fixed point, including cycles. Partial callback loads/stores remain unresolved; field-copy analysis does not remove unattributed write or registration obligations.

A copy from one known global object uses that object’s initializer and all stores that can reach it, following private caller arguments. A store with an unresolved destination still contributes to every matching object. Calls retain the whole nominal field target set. The report includes 124 object-specific source summaries. They do not close unresolved writes or registrations.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/sc-object-effects-20261007/discovery-final.json`, `results/sc-object-effects-20261007/lower.so`.

[Full technical record and rounds](../../history/2026-10-10-sc-static-calls-rounds.md#indirect).
