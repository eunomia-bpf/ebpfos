# HAProxy TCP forwarding through SOCKMAP

This folder holds the committed records of use case C10 of [the use-case inventory](../../../docs/evaluation/use-cases.md#c10-haproxy-tcp-forwarding-through-sockmap): HAProxy relays each byte of a raw TCP connection through user space (recv then send); a stock kernel offers SOCKMAP, but a service cannot opt into it without changing HAProxy.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

**Reproduce.**

```sh
python3 tools/eval/workloads/nginx.py --tree /workspaces/store/trees/edit-loop-native --package /workspaces/store/trees/edit-loop-native/raw/haproxy-tcp-20261130/component/package --out /workspaces/store/trees/edit-loop-native/raw/haproxy-tcp-20261130/preflight --server haproxy --preflight
```

Committed in the folder: `haproxy_guest.py`, `perf_guest.py`, `diag_guest.py`, `diag_decision.py`, `diag_perf.py`, `ebpfos_ptview_mm_retain.c`, `ebpfos_rule_bind_view.c`, `lease-swap-lock.patch`.
