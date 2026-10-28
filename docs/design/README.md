# Design documents

[../design.md](../design.md) holds the end state and the required properties P1–P10, the proofs plan and the prior systems. Its text is the original 2026-10-12 design and is not rewritten. The files here record how the work proceeds toward that end state. They were split out of the 2026-10-25 supplement on 2026-10-27, at the operator's request ("设计文档可以拆分成好几个, 确保清晰").

| File | Contents |
|---|---|
| [staged-plan.md](staged-plan.md) | Rules, delivery order, architecture as built, link-time checks, things not in the design |
| [linking.md](linking.md) | Dyn link in eBPF's form: programs, bpf_link, cgroups, operations-table objects, bpftool |
| [components.md](components.md) | What a component is, its versions and operations |
| [compilation.md](compilation.md) | Unlowerable functions stay native as a whole; KOperations deferred |
| [verifier-scope.md](verifier-scope.md) | Verifier guarantee options A–F |
| [shared-data.md](shared-data.md) | Data in place, layout versions, the migration epoch |
| [scale.md](scale.md) | Scale as a constraint, current numbers |
| [code-map.md](code-map.md) | Code map and tools layout |
| [consistency.md](consistency.md) | Spatiotemporal consistency: the Cordis mapping, the property, the gaps and the model plan |
| [changes.md](changes.md) | Dated design changes with the operator's words |

Rules for agents live in [../../AGENTS.md](../../AGENTS.md). The current TODO is [../implementation.md](../implementation.md).
