# Integer source effects — 2026-10-09

Discarded candidate: the saved audit records zero canonical effect delta.

Saved host run: `results/sc-integer-source-effects-20261009.tar.gz`, compared with fixed-dependency `7e39e82d` merged-flow reports using canonical IR/BTF. This review ran no compiler or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Recover exact integer source spans in aggregate effect analysis | Unmeasured; original WK acceptance pending | Saved integer-source, exact-bits, dominance, native-overlay and refusal controls pass; no KVM differential was run. |
| Whole-image host effect comparison | Unmeasured; closure delta unknown | No new complete zero clears or copies; no withdrawn producers, global effects added/removed, replaced scopes or newly closed callback fields. |

[CSV pages](INDEX.md) retain source/tool observations, baseline/candidate comparisons, actual call/target/dispatch projections, controls, commands and diagnostics. Global unknown writes remain 23,744 and scoped unknown writes 602; unresolved indirect calls remain 3,514 and closed native callback fields zero. Probe candidates are source-analysis opportunities, not new producers or admissions. The leading `struct clocksource.read` ranking uses historical WK/CORE `061904`; the then-active `091650` preparation predates the rule.

The initial `control-diagnostics/indirect_calls-suite.log` nonzero child exit remains alongside final controls. Static-call open and field-selection rejection logs also remain. Unknown writes/values are refused, source copies include only known global spans, and mapping/prototype facts are not guessed. Host verdicts and saved publication checks do not establish stock admission, source equivalence, concurrency, whole-kernel closure or BusyBox boot. Saved identities and missing invocation/outcome evidence retain their original scope.

All indexed CSV observations are unchanged; earlier reader corrections remain in Git history. Repeated log observations retain counts and first/last source coordinates rather than repetition ordering. No canonical IR/BTF/images or objects were copied.
