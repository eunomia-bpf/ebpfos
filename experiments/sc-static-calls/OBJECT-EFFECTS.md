# Copies from known callback objects

The C++ LLVM pass now follows callback copies from a known global object,
including addresses passed through private helpers. The source summary uses
that object's initializer and every store whose destination can reach it.
An unresolved destination still contributes to every matching object. Calls
continue to use the complete nominal BTF record/member target set.

The compiler control has two objects of the same source type holding two
different methods. Its private copy helper reads only the first object;
the destination set contains only that method and lowers to its direct call.
A call through the original source field retains both methods. The typed
publication table retains the source field dependency and encodes both
source objects consistently. An unknown writer keeps the copied set open.
An incompatible source-field prototype also propagates through the copy,
even when the candidate matches the destination prototype.

The saved canonical IR/BTF yields **124 object-specific source summaries**.
Known field targets and completeness are unchanged: 1,557 fields, zero
closed field sets, 23 closed calls, 21 lowered calls and 14 encoded private
callback parameters. There are still 3,447 indirect calls after lowering.
The 1,449 callback producer records remain incomplete registration effects.
Array instances within one object remain combined; absent or unmapped
initializers stay unresolved. No configured-image admission is inferred.

Raw evidence: `results/sc-object-effects-20261007/`: `discovery-final.json`,
`source-summary.json`, `target-changes.json`, `controls-final.log`,
`controls-final/object_copy_fixture.json`,
`controls-final/object_copy_open_fixture.json`,
`controls-final/object_copy_prototype_fixture.json`, `bindings.json` and
`lower.log`. Static-call compiler controls pass as well. The corrected
[53-function static-call measurement](MEASUREMENT.md) remains the baseline.

[Compiler argument](../../docs/idioms/function-pointer-calls.md).
Live runtime publication, saved callable identities across versions,
object/view ownership, drained epochs and rollback remain unimplemented.

M2's existing closure analysis reports **zero additional barrier exits**
for this step. The cumulative indirect-call result remains eight: seven
reach unavailable bodies and one reaches a closed graph awaiting admission.
The frozen comparison remains 73/21,462 admitted (0.3401%); it does not
replace the separately advancing shared M2 headline. Raw incremental and
cumulative measurements are `measurement-step/measurement.json` and
`measurement-total/measurement.json` in the run above.

The [expanded closure test](OPS-CLOSURE-TEST.md) compiles this source copy and
its single-target call with the product passes and closure extractor. Stock
admission succeeds in the execution and saved canonical KVM images; 7,168
separate native/eBPF cases match, including the named-object copy. Both
verifier logs report 311 instructions under the unchanged 1,000,000 limit,
with 20 executable bodies in the loaded program. Raw:
`results/sc-object-effects-kvm-20261007/`. No configured-image admission or
live publication is inferred from this synthetic closure.
