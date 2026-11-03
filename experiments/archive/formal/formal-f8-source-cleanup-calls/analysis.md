# Source cleanup calls retain their scope-exit effects

Question: can C cleanup attributes contribute their actual callback effects
to source context contracts, preserving scope-exit order and lifetime points
through the existing call analysis?

The baseline source facts replace Clang cleanup elements with an unknown
effect. `before.log` reproduces an unresolved simple saved-flag cleanup.
Its assertion stops there; it does not establish all later negative outcomes.

Setup: [config.json](config.json) records the existing Clang/LLVM 18 source
and summary builds, retained Linux 7.1.8 KVM image and reusable source, facts,
types, LLVM and checker inputs. The existing flags fixture supplies typed
cleanup callbacks for restore, lock release, sleep and scalar mutation. It
covers nesting, shadowed locals, loops, early returns and `goto`. A Native
callback has an explicit typed capability contract. An unavailable callback
without such a contract remains unresolved in the source unit checks.

The source producer now records each `CFGCleanupFunction` element as the
call that Clang already executes. Explicit and implicit calls share one event
builder. The cleanup attribute supplies the real function declaration and
address of its variable; the actual CFG element supplies ordering, including
reverse declaration order and cleanup before lifetime end. The declaration
location is a display anchor, not an invented scope-exit source position.
The same resource-contract collector handles both forms. Existing source
callee composition retains callback effects; unavailable bodies still need
the existing explicit Native contract premises. No executable call, wrapper
or operation is added.

Integer cleanup locals are implicit address-taking candidates rather than
unconditionally trackable values. Their actual callback uses must meet the
existing typed private-memory footprint. Callee setup keeps aliased caller
storage, actual stores update it, and the later lifetime event clears it.
A return value captured before cleanup remains that value even if cleanup
subsequently changes the local.

The early-return control exposed a separate binding mistake within this
path: an ordinary integer parameter was checked against the stable-pointer
set. That conservatively revoked private storage facts for a function that
branched on its copied parameter. The shared binder now keeps the current
invocation's non-pointer storage without a pointer-stability obligation.
Substitution of scalar arguments as caller resources is still forbidden,
and resource identity still rejects non-pointer value arguments. No caller
ownership is inferred from an integer copy.

| Focused check | Result |
| --- | --- |
| Baseline simple saved-flag cleanup | Unknown effect reproduced |
| Saved-flag cleanup on normal scope exit | Accepted; original IRQ restored |
| Nested and shadowed cleanup locals | Accepted with distinct objects and reverse cleanup order |
| Loop, early-return and `goto` exits | Accepted; effects retained on the actual exits |
| Lock cleanup before saved IRQ restoration | Accepted |
| Saved IRQ restoration before IRQ-shared lock release | Enabled-entry control rejected at its invalid intermediate context |
| Cleanup that sleeps after CLI | Rejected as sleep in atomic context |
| Typed Native cleanup release | Accepted under its explicit contract premise |
| Native release without caller ownership | Rejected; no entry ownership fabricated |
| Cleanup writes zero to saved storage | Actual write established; resulting IRQ state stays off |
| Return captured before cleanup changes the local | Earlier returned flag value retained |
| Unavailable cleanup body without a contract | Remains unresolved; no source certificate produced |
| Existing source/context, assignment, alias, blocking and IRQ controls | Pass |
| Ordinary and observed executable LLVM | Unchanged |
| Existing Lean context/resource targets | Check successfully |
| Generated valid and rejected contracts in real KVM | Pass |

[Results](results.csv) links final evidence. `unit.log` retains the copied
parameter failure. `unit-final.log` retains a Native fixture mismatch:
its identifier tag and pointer call described overlapping but unequal
resource expressions. The fixture now uses the existing typed capability
expression; product overlap rejection is unchanged. `unit-native.log`
retains an expected-error mismatch: enabled entry with the inferred
IRQ-shared lock fails the function context check before the caller ownership
check. `negative-diagnostic.log` preserves the actual reasons. Final claims
use `unit-final-check.log` and `kvm.log` after these corrections.

Limits: KVM executes the unchanged C metadata checker on generated valid and
rejected contracts, not cleanup/source/BPF bodies or physical IRQ instructions.
Unknown callback absence is checked by the source unit tests; it is not a
guest body-execution claim. Source/MC/CFG completeness, callback binding,
typed pointer/value transfer, Native effects and code-generation correspondence
remain premises. Existing Lean targets build without a new cleanup or
end-to-end producer theorem. This records source automatic cleanup order;
it does not establish heap/reference/token ownership, memory bounds, complete
reference-count protocols or full F8. C++ implicit destructors and unsupported
callback memory relations remain unresolved. Source protocols retain calls,
and their existing complete-memory-user restriction is unchanged. Graph cost
and whole-image gain are unmeasured. No verifier, JIT, runtime checker, kernel,
tier, budget or ordinary call-path change is made. MEASURE owns coverage and
program-context parity; the coordinator owns the full suite.

Conclusion: one typed C cleanup rule feeds actual implicit calls into the
existing source call and contract path. Scope exits retain their effects
without granting missing ownership or adding execution to Linux.
