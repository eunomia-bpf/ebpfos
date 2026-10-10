# Nginx’s default worker owner did not fit the mapped guest filesystem

An application’s default privilege setup can fail on a host-mapped guest filesystem before the experiment reaches its intended OS behavior.

## What happened

On 2026-07-28 [07c63721](https://github.com/eunomia-bpf/ebpfos/commit/07c63721) records nginx syntax success followed by `chown(.../client_body_temp, 65534)` returning EPERM in KVM. Raw: `results/experiments/service-config-rotation-preflight/20260728T-service-config-rotation-preflight-v2/`; no policy attachment or state transition ran.

The earlier [June 14 nginx config oracle](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-14-w2-nginx-real-app-config-oracle.md) encountered chown EPERM on the guest’s 9p-shared result filesystem after syntax/path selection succeeded. It moved the nginx prefix to guest-local /tmp while retaining stdout/stderr and JSONL in the persistent results directory. The corrected modified-kernel run was `results/phase1/20260614T-workloads-git-ceiling/`, with pre/post-attach parser failure and attached parser success. Unlike the later root-worker workaround, guest-local storage removed the shared-filesystem restriction; neither observation establishes privilege-separation coverage beyond its stated fixture.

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
