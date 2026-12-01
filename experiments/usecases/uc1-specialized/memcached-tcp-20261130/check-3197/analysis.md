# Normal component check, memcached, 2026-12-01

Question: did the protocol guard added in 7a61a95f15 admit both programs?
Producer 3194; normal guest check 3197.
Both queue and execution receipt returned 0. A completed diagnostic is not full admission.
Setup: frozen Native kernel c6426300d8, 4 vCPUs, 2048 MiB,
existing component exporter with --verify-only and no trusted retry.

| Program | Result | Instruction | Category |
|---|---|---:|---|
| inet_accept | refused | 480 | pointer_provenance |
| tcp_close | accepted | none | verified |

The complete checker text stays in inet_accept.log and tcp_close.log.
The refused load dereferences a newly loaded nullable sk_prot in the inlined
sk_has_account predicate (sock.h:1574). The outer guard did not establish
that second load. The common receive source now captures sk_prot once for
this accounting operation, tests it before dereference, and retains the
stock memory_allocated, signed delta and __sk_mem_schedule predicates.
A null protocol releases the unqueued reply and delegates without consuming
request bytes. Kernel, verifier, Native base and image remain unchanged.
The existing producer's host --dry-run passes for this protocol; all three
protocol dry runs returned 0 before the next guest checks are queued.

Limits: 1 accepted and 1 refused program; no fully verified component,
no cohort, no new throughput, p99 or reply-comparison result. The source
adjustment needs a new producer and normal guest check before measurement.
Raw: /workspaces/store/trees/edit-loop-native/raw/verifyfast-20261201/account-memcached-verdicts/verifications.json.
