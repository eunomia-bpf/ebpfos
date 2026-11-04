# Source IRQ transitions retain their order

Question: can the existing source pipeline derive IRQ disable/enable effects
and preserve their original order through helpers, branches and loops?

The baseline leaves a valid disable–lock–unlock–enable sequence unresolved.
A new focused fixture reproduces that result in `before.log`. The previous
call representation also describes blocking permissions and entry/exit
resource sets rather than each callee source point; that representation cannot
carry a brief enable followed by disable safely.

Setup: [config.json](config.json) identifies the existing Clang/LLVM 18 source
plugin, summary tool and lowering pass, plus the retained Linux 7.1.8 KVM
image. The fixture supplies source-visible IRQ instruction leaves and normal
helper bodies, typed Native lock contracts, a global lock shared with an IRQ
handler, source sleep/assertion macros and task entry bindings. The existing
source/context controls run alongside it. The intended IR-region run is corrected below. Native primitive
resource effects remain explicit trust premises.

The source reader reuses the lowering pass's MC decoder. A single operand-free
volatile x86 CLI/STI with supported clobbers contributes disable/enable at
its actual source CFG point. Neither function names nor assembly spelling
supply the effect. Extra instructions, data directives, operands, branches,
unhandled clobbers and other source targets retain unresolved obligations.
The shared decoder replaces the old decoder body in the lowering pass.

Direct-call analysis now composes the callee's typed action graph at its
source call, retaining its branches, loops, assertions and transient states.
Call entry requirements/exclusions and the caller frame remain present.
Only analysis metadata is expanded; executable functions and calls are
unchanged. Access sites use the resulting analysis block/action position.
The existing resource solver still infers ownership and lifetime loss.

Certificate construction follows reachable source-block/IRQ-state pairs.
This finite state closure retains both IRQ states at joins, including loop
backedges, without unrolling to a depth limit. Each return remains visible.
The declared output records the derived IRQ state; if returns disagree, the
unchanged C checker rejects that contract. A source root still receives no
inferred lock ownership. IRQ-sharing, sleeping and continuous inherited
lifetime use the existing checker rules at all intermediate points.

| Focused check | Result |
| --- | --- |
| Baseline valid disable–lock–unlock–enable | Unresolved; gap reproduced |
| Source instruction leaves, nested and typed-argument helpers | Derived; valid certificates accepted |
| Brief enable inside helper while IRQ-shared lock is held | Rejected: invalid block context |
| Sleeping with IRQs disabled | Rejected: sleep in atomic context |
| Sleep after enable and lock release | Accepted |
| Branch joins and loop backedges followed by enable | Accepted with both input IRQ states |
| Conflicting return IRQ states | Rejected: return obligations differ |
| IRQ assertion in the wrong intermediate state | Rejected: interrupts must be enabled |
| Extra instructions, data directive or source operand | Unresolved; no certificate |
| Non-x86 configured source target | No x86 IRQ effect inferred |
| Existing source, blocking, lifetime, lock and IRQ-duty controls | Pass |
| Ordinary and observed executable LLVM | Unchanged |
| Existing IR IRQ-region lowering controls | Earlier direct invocation did not run main; actual entry passes in the [flags-read run](../formal-f8-source-flag-reads/analysis.md) |
| Existing Lean context/resource targets | Check successfully |
| Generated certificates in real KVM | Pass |

[Results](results.csv) records the focused checks and raw paths. Correction: the recorded direct IRQ-region script invocation returned without calling main and supplies no test evidence. The flags-read run explicitly calls the real entry and records its passing controls. Unit/KVM evidence below is unaffected. Exact source
graphs expose earlier intermediate states, so the unchanged checker can now
reject inherited lifetime loss during block validation and a blocking mutex
at its acquisition. Existing negative controls retain rejection with those
raw reasons. The previous opaque-assembly control uses a multi-instruction
body because a single source CLI is now within the supported class.
Reusable baseline facts, final source/facts/IR and guest checker are retained
in the configured input directory.

Limits: KVM executes the unchanged C metadata checker on generated
certificates; it does not execute these source bodies, BPF bodies or privileged
CLI/STI instructions. MC decoding and faithful configured source CFGs, typed
resource identities, complete call bindings, Native effects and code-generation
correspondence remain premises. Analysis graphs can grow with acyclic call
composition. Recursive or ambiguous effects remain unresolved. The model
records STI as IRQ-enabled immediately; it does not prove the hardware's
instruction-shadow behavior. Saved flags/restore, physical reference/lifetime
derivation and complete F8 remain open. Existing Lean models check without a
new source/MC correspondence theorem. No verifier rule, tier, kernel code or
ordinary call path changes. MEASURE owns program-context parity and coverage;
the coordinator owns the full suite.

Conclusion: the shared source pipeline can now derive single-instruction
IRQ disable/enable effects and retain their order across calls and control
flow. The existing checker distinguishes valid sequences from transient
IRQ, sleep, lifetime and return-state violations.
