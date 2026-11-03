# Lock diagnostics retain typed source duties

Question: can lock diagnostics retain the actual resource and enforce presence
or absence at their original source points, including after a release?

The old reader leaves ordinary held assertions as unbound `requires_lock`
markers. It also misses held-once and not-held diagnostics. Focused controls
reproduce an unresolved valid held check and old certificates that accept
missing held-once ownership or an absence check while the lock is held. No
unsafe source function or BPF body executes.

Setup: [config.json](config.json) records Clang/LLVM 18, rebuilt existing source
and summary tools, and the retained Linux image used with KVM. The existing
alias fixture includes the actual compiler context header and minimal lock
diagnostic macros matching their diagnostic-off forms. It covers direct and
nested macro arguments, read/write forms, helper calls, missing scopes and
checks after release. Opaque primitive effects remain Native trust premises.

The existing resource-argument handler now covers held, held-read, held-write,
held-once and not-held diagnostics. It uses the shared typed AST binder and
original CFG point. Held forms become required resources; not-held becomes a
local exclusion. Shared mode stays recorded, and neither assertion supplies
an acquisition or a write permission. Missing argument evidence remains an
obligation. Macro expansion and executable source instructions stay intact.

The additional absence case exposed a solver error: every local exclusion
was also exported as an entry exclusion. A function requiring a held lock,
releasing it and then checking absence was incorrectly called contradictory.
The solver now validates exclusion against the state at that point. Entry
absence still follows from the solver's initially absent touched resources.
A not-held check before a required release, or while the lock remains held,
still fails. The redundant contradiction test is removed; actual conflicting
entry requirements fail at the entry exclusion itself.

| Focused check | Result |
| --- | --- |
| Old valid held diagnostic | Unresolved; regression reproduced |
| Old held-once and not-held duties | Missing; old metadata accepted invalid cases |
| Typed direct/nested held, read and write forms | Original resource required; no ownership supplied |
| Held-once without the required scope | Rejected by the C checker |
| Not-held while the lock is held | Source resource violation retained; no certificate |
| Release followed by absence | Valid source effect and composed certificate |
| Absence before a required release | Still rejected |
| Read/shared marker | Preserved without a write grant |
| Existing source/context, contract and IRQ-sharing controls | Pass |
| Ordinary and observed executable LLVM | Unchanged |
| Existing Lean resource model | Checks successfully |
| Generated certificates in real KVM | Pass |

[Results](results.csv) links the raw controls. The C++ pointwise regression
fails its expected assertion before the solver fix; the final resource-flow
unit passes. Lean already states exclusions at each reached source point;
the focused target checks without a new theorem. Its source/transfer
correspondence assumptions remain explicit. Reusable final facts and guest
checker, plus baseline source facts, remain in the recorded input directory.

Limits: the guest executes the unchanged C metadata checker, not source
functions, BPF bodies or physical lock operations. Source resource identity,
complete CFG/call coverage, Native effects and code-generation correspondence
remain premises. Unsupported pointer expressions remain unresolved. This does
not establish physical IRQ transitions, reference lifetime, complete F8 or
whole-image admission. No verifier rule, tier or ordinary call path changes.
MEASURE owns program-context parity and coverage; the coordinator owns the
full suite.

Conclusion: named lock diagnostics now retain their typed presence/absence
duties. Local absence after release is distinguished from absence on entry,
and invalid ownership still fails the focused unit and KVM controls.
