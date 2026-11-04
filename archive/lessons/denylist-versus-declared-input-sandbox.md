# A fixed denylist did not establish a declared-input sandbox

Hiding one known private file does not establish that a build action can access only its declared inputs. Newly introduced undeclared names can pass a fixed denylist.

## What happened

The July 28 [build-action allowlist implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-build-action-allowlist-policy-implementation.md) replaced the prior literal-private.txt policy with a declared-input decision: pass allowed names and hide undeclared lookup and readdir names. It used an 8192-entry map and a 4096-name declaration limit; capacity was checked during the repaired preflight. The document distinguishes this policy from per-file target registration. The earlier preflight’s success covered its fixed hidden file, not arbitrary undeclared inputs.

## Root cause

The old oracle and policy enumerated a negative example rather than the actual declared-input contract. General sandbox coverage inferred from that example was unsupported.

## Options and trade-offs

A denylist is cheap and adequate for an explicitly bounded visibility example but cannot exclude unknown names. An allowlist represents the declared set at map-update and lookup cost, with explicit capacity and namespace coverage. Passing an allowed name to lower Linux preserves lower permissions and file semantics; redirecting every file requires many target registrations and lifetime work. The historical pathname policy was not a complete sandbox against every Linux access path. Today’s compiled Linux still needs the workload’s real access rules and stock admission, not an enlarged native VFS hook. No runtime speed claim follows.

## Decision and rule location

The historical build policy moved to declared inputs. Its custom-hook implementation is retired; [design Components and Measurement](../../docs/design.md) and [directory hiding versus access control](directory-hiding-versus-access-control.md) retain the ownership and claim boundary.

## Notice it early

Create an undeclared file after preparing the policy and check both lookup and enumeration. Compare the tested names and access paths with the source sandbox contract.
