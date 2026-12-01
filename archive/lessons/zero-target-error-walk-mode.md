# Invalid target errors depended on pathname walk mode

Validation placed after a pathname fast-path branch can give one malformed request different errors depending on cache and RCU state. That violates a stable failure contract even if both paths reject it.

## What happened

The July 28 [fault-matrix implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-namei-ext-rq3-fault-matrix-implementation.md) reports target ID zero checked after selecting RCU versus reference walk. Kernel 1e81d4793c78b7667d0798248c70c0b15a2c3877 moved the check before the branch. The integrated KVM preflight results/experiments/agent-workspace-rq3/20260728-rq3-full-preflight7/ tested cold and warm zero-ID calls in one lifecycle and observed EINVAL, distinct from ENOENT for an unregistered nonzero ID. This was a custom-hook kernel protocol, not a new stock-verifier result.

## Root cause

Input validation was coupled to walk implementation and lookup state rather than the request’s meaning.

## Options and trade-offs

Validate the mode-independent malformed input once before branching: small effort and preserved failure behavior. Duplicating checks in both paths can work but risks drift. Accepting either errno simplifies an oracle while hiding the actual contract mismatch. Retrying in reference walk adds cost and may repeat side effects without repairing semantics. Today’s compiled Linux must retain its original errors and retry rules; stock safety alone does not prove them. No performance result followed.

## Decision and rule location

The historical resolver and cold/warm oracle were repaired. [Design Verification and Measurement](../../docs/design.md) owns source-faithful failure semantics under stock admission; [CONTRIBUTING.md](../../CONTRIBUTING.md) prohibits verifier weakening.

## Notice it early

Run the same malformed request with warm and cold pathname state. Compare exact errno and lower-object effects, not simply whether both calls failed.
