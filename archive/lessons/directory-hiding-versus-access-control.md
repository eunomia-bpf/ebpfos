# Hiding backing names in readdir did not deny direct access

A directory listing can omit a file while direct lookup still opens it. Presentation of a view is not an authorization boundary.

## What happened

The [June 15 parent-policy implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-w4-parent-scoped-cache-policy-implementation.md) and [same-day review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-w4-parent-scoped-cache-policy-review-revision.md) explicitly corrected the June 15 .local backing description: readdir aliases omitted backing names, but the suffix guard passed direct foo.local lookup to the lower filesystem. The parent witness `results/phase1/20260615T-w4-parent-final-poc/` passed its compile/content checks; the review withheld secure-hiding and production-policy claims. This records an established API behavior and claim correction, not an executed unauthorized-secret-access incident.

## Root cause

Enumeration and lookup used different rules, and the backing-name guard intentionally preserved lower lookup. The reports directly state that behavior.

## Options and trade-offs

Keeping presentation-only hiding is cheap and useful when no access restriction is claimed. Real authorization needs the appropriate complete lookup/access/credential rules, at greater OS implementation and test effort. Conflating HIDE or readdir omission with denial changes the stated security contract without enforcing it. Stock verification checks program safety, not whether a pathname policy supplies complete authorization. Today’s component-owned Linux must retain actual source access semantics; these old view tests establish no general fidelity or performance result.

## Decision and rule location

The historical documentation described readdir hiding without access-control credit. [Design P4](../../docs/design.md) owns Linux behavior; [AGENTS.md Safety invariant/Execution evidence](../../AGENTS.md) owns real safety properties and honest claims.

## Notice it early

Try direct access to the omitted name and follow the credential/lookup path. State whether the requirement concerns what is listed or what can actually be opened.
