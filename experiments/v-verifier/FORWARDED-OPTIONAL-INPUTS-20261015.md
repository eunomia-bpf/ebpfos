# Forwarded object inputs retain source nullability

| Rule / scheduler worklist | Size | Advanced | Newly admitted | Lost | Differential |
|---|---:|---:|---:|---:|---|
| Proof-aware forwarded object interfaces | 32 | 1 | 0 | 0 | Deferred until admission |

[Every function](FORWARDED-OPTIONAL-INPUTS-20261015.csv):34 paired originals,
including2 frontier controls;68 final KVM loads after a6-function/12-load PoC.
Three admissions remain. `sugov_kthread_stop` passes its map-to-object entry
stop and reaches a body-level trust refusal. Nineteen trace bodies retain
`ignore_event` binding stops. Same-phase position changes get no advance credit.
Next: preserve the loaded object's type and prove its lifetime at the native
consumer; a NULL check alone supplies neither trust nor a reference.

A consumer's object requirement is not an incoming non-NULL proof. Preserve
checked source annotations and inferred/closed facts; otherwise retain a
nullable nominal interface and let the existing checked-use pass guard its
required uses. The common diagnostic caller now uses that same inference.
Every caller, native prototype, field and lifetime obligation remains checked.
No per-function handling, kernel, per-CPU or KOperation change.

[Costs per function](FORWARDED-OPTIONAL-INPUTS-20261015-costs.csv):44 extra root
NULL checks /152 BPF slots (1,216B) across25 roots; at most2 extra checks/root.
Non-root guard costs are unchanged. Runtime cycles are unmeasured. All34
source bodies compare equal before lowering.78 forwarding controls pass both
ordinary and early-contract pipelines, including checked non-NULL facts;
optimization-only attributes remain insufficient. The initially incorrect
expectation for an existing checked memory precondition is retained.
[Counts](FORWARDED-OPTIONAL-INPUTS-20261015-counts.csv).

Raw `results/v-forwarded-optional-object-inputs-20261015/`:paired plans/verdicts,
per-object authority, compressed KVM triplets and checked build archive.
Inputs reuse the preceding V worklist:15 exact WK084851 inputs and19 selected
WK093420 reconstructions; each pair shares source/tools/authority and actual
ELF c46e44a960b1 /boot88c947901ce9, with unchanged verifier budgets. No body
executes. WK acceptance and common in-place execution remain pending.

[Regressions-first replay and withdrawn candidate](TYPED-MEMORY-REGRESSIONS-20261015.md).
