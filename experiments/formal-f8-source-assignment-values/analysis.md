# Converted source assignment results

Question: can the existing source context analysis retain an integer `=`
expression's value in conditions, chained assignments, helper returns and
arguments while preserving destination conversion and source sequencing?

The valid baseline fixture rejects a direct assignment-conditioned restore
with `return obligations differ` in `before-valid.log`. `before.log` is an
initial fixture compilation error, not evidence of that rejection. The
baseline assertion stops at the direct case; it does not establish all later
negative outcomes.

Setup: [config.json](config.json) records Clang/LLVM 18, existing source and
summary build commands, retained Linux 7.1.8 KVM image and reusable source,
facts, types, LLVM and checker inputs. The existing source flags fixture
supplies ordinary, Boolean, `_BitInt`, signed/unsigned bit-field, helper and
short-circuit controls. Existing context, lock, source alias, blocking and
IRQ-sharing controls accompany the new cases. All use the existing producer,
serializer and C metadata checker.

The source CFG producer now records every supported integer assignment as
an existing scalar update result. The store carries destination conversion;
bit-fields use their actual field width rather than their integer storage
width. Compound operations keep their existing Clang computation types and
use the same destination conversion. Existing scalar transfer captures the
converted result in its expression cell at the store, then converts it to the
assignment expression's type. A later mutation does not reread or replace
that earlier result. No arithmetic evaluator or new operation is added.

The first candidate exposed a missing edge relation in a direct `&&`
condition: Clang represents its left condition with a logical-operator CFG
terminator. Previously only statement terminators supplied truth labels,
leaving a false bypass even when the left value was known true. The source
producer now retains Clang's true/false successor order for `&&` and `||` as
well. Existing fact evaluation removes only established false edges; unknown
conditions preserve feasible alternatives and loop closure remains uncapped.

An integer assignment result is a captured value, not a publication of the
pointer used as its destination. The existing pointer-use footprint therefore
handles it like a captured scalar read. Its actual store event still checks
the destination, stored value and unsupported expressions. Returning a cast
pointer address or hiding one in generic selection retains unknown private
storage; a helper returning `*slot = value` can preserve its integer result
when bound through the existing proved private-storage path. Bare memory
receives no new premise or ownership.

| Focused check | Result |
| --- | --- |
| Baseline direct assignment condition | Missing relation reproduced |
| Condition and chained integer assignment results | Accepted; original IRQ state restored |
| Source helper return and argument assignment | Accepted |
| Boolean and `_BitInt` destination conversions | Accepted with actual conversion |
| Signed and unsigned bit-field results | Accepted with field precision and signed extension |
| Sequenced mutation after an earlier assignment result | Accepted; captured earlier value retained |
| Direct `&&` and `||` conditions | Accepted with source successor truth labels |
| Private source helper returns its stored integer | Accepted under the existing storage premises |
| Unknown short-circuit branch | Different returns still rejected when the outcome matters |
| Narrow integer or bit-field loses IF | Enabled-IRQ assertion still rejected |
| Wrong mask, cast pointer address or hidden pointer expression | Relation remains unknown; restore rejected |
| Field value and control protocol pairs | Unused field values remain delegated to F7; observed controls remain distinct |
| Existing source/context, memory alias, compound and IRQ controls | Pass |
| Ordinary and observed executable LLVM | Unchanged |
| Existing Lean context/resource targets | Check successfully |
| Generated contracts in real KVM | Pass |

[Results](results.csv) links final unit and KVM output. The initial candidate
unit failure retains the missing logical-edge case. Final evidence uses the
logical-edge source build, summary build and final unit/KVM runs. The initial
Lean invocation lacked `lake` in PATH; the retained toolchain invocation in
`lean-final.log` checks the existing targets. The signed one-bit assignment
control deliberately elicits Clang's conversion warning. No unsafe source
body executes in the guest.

Limits: KVM executes the unchanged C metadata checker on generated contracts,
not source/BPF bodies, physical flags or IRQ instructions. Source/MC/CFG,
typed value transfer, bit-field conversion, pointer-use coverage, Native
effects and code-generation correspondence remain premises. Existing Lean
models build without a new producer or end-to-end correspondence theorem.
The change establishes no memory bounds, reference/token ownership or
lifetime. Unsupported arithmetic, complex memory aliases, relational entry
contracts, complete F8 and whole-image admission remain open. Graph cost is
unmeasured. Source protocol comparisons require both sides regenerated with
the same producer. No kernel, verifier, JIT, runtime checker, tier, budget or
ordinary call-path change is made. MEASURE owns program-context parity and
coverage; the coordinator owns the full suite.

Conclusion: one source assignment rule retains the value actually stored,
and source logical edges preserve its sequencing through conditions. Unknown
values and pointer escapes continue to leave obligations unproved.
