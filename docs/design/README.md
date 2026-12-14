# Design documents

[../design.md](../design.md) holds the end state and the required properties P1–P10, the proofs plan and the prior systems. Its text is the 2026-10-12 end-state design; sentences that approved changes affect are edited in place, as recorded in [changes.md](changes.md). The files here record how the work proceeds toward that end state. They were split out of the 2026-10-25 supplement on 2026-10-27, at the maintainer's request ("设计文档可以拆分成好几个, 确保清晰").

| File | Contents |
|---|---|
| [staged-plan.md](staged-plan.md) | Delivery order, three program tiers and constraints |
| [next-plan.md](next-plan.md) | Post-baseline plan: untrusted-compiler TCB removal, full-path verified scopes, and engineering standards |
| [linking.md](linking.md) | Dyn link in eBPF's form: programs, bpf_link, binding rules, operations-table objects, bpftool |
| [components.md](components.md) | Minimal function components, attached members, ownership and entry coverage |
| [compilation.md](compilation.md) | Native only where the backend or JIT cannot emit; inline assembly as native bytes (trusted tier); KOperations deferred |
| [verifier-scope.md](verifier-scope.md) | Verifier guarantee options A–F |
| [shared-data.md](shared-data.md) | Data in place, layout versions, the migration epoch |
| [scale.md](scale.md) | Scale, evidence definitions and pointers to the measurement command's reports |
| [../../formal/design.md](../../formal/design.md) | Running-system semantics, guarantees and proof plan; paper in `formal/paper/` |
| [changes.md](changes.md) | Dated design changes with the maintainer's words |

Rules for agents live in [CONTRIBUTING.md](../../CONTRIBUTING.md). The current TODO is [../implementation.md](../implementation.md).

Each topic above states its current decisions in one text. Read
[changes.md](changes.md) as the dated record: later entries control when the
frozen baseline or an earlier entry differs.
