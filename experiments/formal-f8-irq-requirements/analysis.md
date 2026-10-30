# Source IRQ assertions become checked context duties

Question: can the source producer retain IRQ-enabled and IRQ-disabled duties
at their original points and through direct calls, without treating an
assertion as a change of IRQ state?

The old producer recorded IRQ-disabled assertions but left their resource
summaries unresolved. IRQ-enabled assertions disappeared entirely. The old
enabled-assertion certificate contains no duty and is accepted by the C
checker even with IRQ-disabled entry metadata. This is a reproduced source
metadata defect; no unsafe source function or BPF body executes.

Setup: [config.json](config.json) records Clang/LLVM 18, the rebuilt existing
source and summary tools, and the retained Linux image used with real KVM.
The existing sleeping/source fixture supplies minimal empty assertion macros
matching the kernel's diagnostic-off form. It covers direct and nested
assertions, helper calls, branches, loops, contradictory requirements and an
opaque physical IRQ instruction. Original entry facts, Clang capture and
opaque Native effects remain premises. The guest executes the existing C
metadata checker with generated certificates.

The shared source producer now captures both Linux assertion forms. The
resource solver retains reachable IRQ requirements, and direct-call summaries
carry them to the call point. Supported source effects keep IRQ state
unchanged; an unresolved physical IRQ transfer still prevents a complete
summary. The common context certificate and C checker check each requirement
against the current recorded state. These metadata operations change neither
IRQ state nor resource ownership. Existing operation numbers are preserved;
the new operation cases are appended.

Nested empty macros exposed a separate source-point gap in this path. Their
CFG points come from the inner macro's replacement body. Matching exact
expansion ancestors binds those points to that invocation while keeping
other tokens of an enclosing macro separate. The existing lock/sleep marker
controls continue to reject sleeping under a held lock.

| Focused check | Result |
| --- | --- |
| Old IRQ-disabled source assertion | Unresolved; regression reproduced |
| Old IRQ-enabled assertion with IRQ-disabled entry | Duty omitted; old metadata accepted |
| Direct, helper, nested, branch and loop assertions | Required IRQ state retained and checked |
| Contradictory enabled/disabled duties | Rejected for each incoming IRQ state |
| Assertion after save/restore | Checks the state at that point |
| Temporary IRQ enable followed by a disabled assertion | Rejected before a later disable can hide it |
| Original task, softirq, hardirq, NMI and boot state controls | Pass |
| Missing ordered-source evidence or opaque physical IRQ assembly | Remain unresolved |
| Reachable versus unreachable resource-flow duties | Pass |
| Ordinary and observed executable LLVM | Unchanged |
| Lean IRQ requirement and state preservation | Pass |
| Generated IRQ certificates checked in KVM | Pass |

[Results](results.csv) retains intermediate failures and final evidence. An
outdated KVM test name started no guest. The first nested source run found
the expansion gap. After that fix, an IRQ guest test still expected a reason
prefix while the existing helper compares full error text. Correcting that
test expectation gives the credited passing IRQ guest run. The separate
sleep-marker guest control passed in the preceding run. A first Lean launch
used the wrong toolchain home and did not check a proof; the final invocation
uses the retained Lean 4.19.0 installation and passes. Reusable source facts,
certificates and guest checkers remain in the recorded input directory.

`ContextTyping.lean` adds a state-preserving IRQ requirement primitive.
`permitted_irq_requirement` establishes its required state, and
`checked_irq_requirement` applies that result to every reached assertion in
a checked graph. Existing generic execution-preservation proofs still check.
These are mathematical results for the supplied graph and entry facts, not
a proof of the Clang producer or C/Lean correspondence.

Limits: the guest runs metadata checks, not physical IRQ instructions, source
functions or BPF bodies. Source IRQ save/restore, reference acquisition and
complete lifetime derivation remain open. A complete summary still needs
faithful source capture and complete opaque Native effects. No verifier,
program tier or ordinary call-path instruction changes. This is focused F8
mechanism evidence, with no whole-image gain or coverage claim. MEASURE owns
program-context parity and failure ranking; the coordinator owns the full
hourly suite.

Conclusion: both source IRQ-state assertions now become ordered, checked
context duties across supported calls. They supply no state change, and a
wrong state remains a refusal in focused unit and real KVM controls.
