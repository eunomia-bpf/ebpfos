# Wait and network effect classification (2026-10-02)

The combined contract treated two `do_wait_intr_irq` calls in eventfd,
seven wait operations in pipe (`__init_waitqueue_head` twice,
`init_wait_entry` twice, `schedule` three times), and dummy's
`netif_carrier_on/off` as provider handle calls. The kernel wait operations
initialize queues or entries, or hand off a lock and block; the carrier
operations update a shared net device and fire link-watch effects. The
existing `tools/componentizer/net_effect_pass.cpp` already lowers carrier
on/off through a generic L1 net effect. They belong in the `wait` and `net`
effect categories of the planner's proposed service catalog.

| Object | Combined L1 / handle before | Combined L1 / handle after |
| --- | ---: | ---: |
| eventfd | 3 / 30 | 5 / 28 |
| pipe | 42 / 207 | 49 / 200 |
| brd | 0 / 2 | 0 / 2 |
| dummy | 1 / 4 | 3 / 2 |

The planner rerun preserved all cut positions, before/after crossing counts,
inlined-helper counts, unresolved imports, same-build BTF checks, and the
337-candidate coverage screen. Raw generated tables:
`results/p-effect-wait-net-20261002/`. The new classifications are semantic
proposals. In particular, a wait binding must preserve
`do_wait_intr_irq`'s unlock, interruptible sleep, and relock behavior;
classification alone does not provide that binding, verifier admission, or
execution. No new guest run was made. Arena compat supplies isolation, not
verification.
