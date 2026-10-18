# Acceptance PoCs (from docs/poc-review-2026-10-17.md)

Each owner updates its own row when status changes: pass, fail with reason, or landed in the product with a commit.

| # | PoC | Owner | Status | Result | Landed |
|---|---|---|---|---|---|
| 1 | End-to-end field hints | U, V | unaccepted; U time box failed | No mutable-field read fact closes all writers, initialization, publication, replacement and lifetime; hint-linked gain 0. [Checkpoint](../experiments/u-imports/field-hint-timebox-20261017/analysis.md). | Supporting writer metadata `679031c56`, alias repair `49ede71a4`; failed-window record `3bc424f3f`; no accepted hint rule. |
| 2 | Composable boundary contracts (runqueue lock, IRQ, RCU, per-CPU entry contexts) | P | in progress | | |
| 3 | Complete retry and loop semantics | U | open; partial cleanup landed | Iterator failure cleanup advances 21/admit 11/lost 0; exhaustion, partial effects and caller error semantics remain unproved. [Scoped result](../experiments/u-imports/null-iterator-exits-20261018/analysis.md). | Compiler `b49cd81f7`; four scoped DMA links `bf52ed342`; complete PoC unaccepted. |
| 4 | Closed ABI and dispatch composition | P | in progress | | |
| 5 | Joint runtime state and effect rollback | RT | in progress | | |
| 6 | Per-process shared-state compatibility | RT | in progress | | |
| 7 | Bootstrap composition | later | open | | |
| 8 | Matched cost and usefulness | WK | in progress | | |
