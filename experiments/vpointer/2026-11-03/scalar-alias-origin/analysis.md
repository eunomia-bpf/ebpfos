# Preserve authored address-only declarations

Self-review of `91a2950c71` found that its const-void loader shape alone could
also match an authored address-only descriptor. A control with that exact shape
but a source-frontend compilation unit reproduced a binding to native storage:
the binder discarded the authored source witness. This is a source-fidelity bug,
not evidence that a pointer or write contract was admitted.

Only the existing native-symbol relocation emitter supplies the generated,
line-zero const-void descriptor without a retained source witness. Its producer
identity now has one definition shared with the binder. The binder checks that
origin before treating a present source description as generated. Truly absent
source and explicitly saved empty witnesses still use the closed integer-read
alias proof. Authored declarations stay intact. No call-path instruction,
function-specific condition or typed-store rule changes.

The existing nine relocation tests pass (30.05 seconds), including the new
negative control and unchanged-module check. The old alias SDK reproduces the
negative control's incorrect binding; the final guarded SDK preserves it. This
extends an existing test rather than adding a test case.

Both real KVM replays of the same fixed 47 roots complete with **15 verified,
32 trusted, zero native**. All 47 admission outcomes, terminal causes and exported
executable sections are unchanged. The remaining causes are pointer_provenance
28, field_authority 2 and return_abi 2. The after plugin is built from current
shared source; this focused safety correction makes no additional coverage gain
or clean-tree SDK-isolation claim. The separate whole-class experiment retains
its captured compiler identities. Raw receipts and exact paths are in config.json.
