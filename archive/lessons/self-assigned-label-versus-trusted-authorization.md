# An untrusted task supplied its own authorization label

A policy cannot obtain a trusted authorization fact merely by accepting a label supplied by the task it is supposed to constrain. The label’s meaning and who may assign it are separate from whether the policy program is memory-safe.

## What happened

The [July 16 review](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/技术担忧清单-2026-07-16.md), candidate K1, identifies the proposed agent-supplied information-flow label as forgeable under the candidate’s own threat model. It reasons that falling back to trusted static labels removes that supposed distinction, and that a filesystem-only policy does not mediate network channels. This is a historical threat-model critique; no forged-label acceptance or information-leak experiment is retained. The earlier doc08 discussion cited by the review is not present in the committed package, so this record limits its evidence to that review’s explicit finding.

## Root cause

Inference: the proposal treated an application description of itself as authority to permit its own operations. Verification of the policy code does not establish the trustworthiness of external label contents.

## Options and trade-offs

Trusted control-plane assignment can make label meaning enforceable, at provisioning and lifecycle effort. Self-assigned labels can be useful for cooperative diagnostics when no adversarial guarantee is claimed. Authenticating a particular assigning authority may be appropriate for a concrete threat model, but redundant signatures do not prove the label true or cover omitted channels. Complete information-flow enforcement needs the actual relevant operation boundaries and ownership, much greater effort. Today compiled Linux preserves its real authorization behavior; stock verifier acceptance of a callback supplies no external-identity or whole-system information-flow theorem. No performance result followed.

## Decision and rule location

The reviewed candidate was rejected as a unique trusted enforcement mechanism. [Design What is proven/P4](../../docs/design.md) owns precise guarantees and source behavior; [AGENTS.md Safety invariant and Execution evidence](../../AGENTS.md) owns honest claims and excludes checks without a real protected property. No new label, signing or admission mechanism is authorized by this lesson.

## Notice it early

Trace each authorization input back to the actor permitted to set and change it. Try a task assigning itself the allowed label, and enumerate access channels omitted by the policy before making an enforcement claim.
