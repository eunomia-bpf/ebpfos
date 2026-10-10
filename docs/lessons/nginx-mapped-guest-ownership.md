# Nginx’s default worker owner did not fit the mapped guest filesystem

An application’s default privilege setup can fail on a host-mapped guest filesystem before the experiment reaches its intended OS behavior.

## What happened

On 2026-07-28 [07c63721](https://github.com/eunomia-bpf/ebpfos/commit/07c63721) records nginx syntax success followed by `chown(.../client_body_temp, 65534)` returning EPERM in KVM. Raw: `results/experiments/service-config-rotation-preflight/20260728T-service-config-rotation-preflight-v2/`; no policy attachment or state transition ran.

## Root cause

Nginx defaulted its worker to nobody while the guest-root fixture lived on a mapped filesystem that refused the ownership change.

## Options and trade-offs

Using `user root;` made this narrow pathname/reload fixture executable at little cost; it deliberately did not test privilege separation. Guest-local storage could preserve a multi-UID setup with more preparation. Neither choice alters stock verification. P4 requires stating the resulting workload scope.

## Decision and rule location

The historical configuration sets its fixture UID explicitly. Current execution-claim scope lives in [AGENTS.md](../../AGENTS.md).

## Notice it early

Run the physical application control before attaching policy; inspect temporary-directory ownership as well as syntax.

## Related lessons

[workload oracle boundaries](workload-oracle-boundaries.md), [benchmark storage backing](benchmark-storage-backing.md).
