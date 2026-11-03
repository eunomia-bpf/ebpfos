# Builtin pointer round trips retain resource identity

Question: can source resource tracking preserve builtin `&*p` and `*&p`
without treating pointer loads, mutations or escaping addresses as ownership?

Setup: [config.json](config.json) records Clang/LLVM 18, the rebuilt existing
source plugin and summary tool, and the retained Linux image used with KVM.
The existing alias fixture supplies typed lock declarations, local and
parameter pointers, helper calls, nested expressions and negative controls.
External primitive effects remain Native trust premises. The guest runs the
existing C metadata checker on generated certificates.

The old production tools leave the round-trip summaries incomplete. The
shared resource binder now cancels only opposite builtin unary pairs, after
binding their operands. The Clang pointer-use reader follows an immediately
dereferenced address through parentheses, then checks its final use. A write
or real address escape remains unsafe. Any uncancelled dereference remains a
loaded pointer needing separate value-flow evidence. Both mechanisms extend
the existing modules; no second source pipeline or checker is introduced.

| Focused check | Result |
| --- | --- |
| Old builtin address/dereference controls | Lost resource identity; regression reproduced |
| Local, parameter, nested and helper round trips | Retain the original typed lock identity |
| Pointer-cell loads, including a load inside a round trip | Remain unresolved |
| Mutation or address escape through a round trip | Remain unresolved |
| Shadowed locals naming different lock objects | Missing original caller ownership still rejected |
| Existing source/context and blocking-call controls | Pass |
| Ordinary and observed executable LLVM | Unchanged |
| Generated certificates through the C checker in KVM | Pass |

[Results](results.csv) records the raw logs. An intermediate diagnostic used
an array of fixture callbacks that the current source root reader did not
recognize, while the source plugin rebuild was still running. The final
fixture uses the existing direct callback fields; only the completed
production builds, final unit run and KVM run are credited. Reusable inputs
remain under `/workspaces/VERIFIER-inputs/build/f8-pointer-identities-inputs`.

The same results table cites the own-input cleanup requested for disk
pressure. Superseded publication scratch was removed, and the retained native
ELF was compressed only after an exact decompression/hash comparison. The
single build directory, reusable tools, prepared inputs and raw results remain.

Limits: this is source address identity, not pointer trust, allocation
lifetime or write authority. Clang capture and Native primitive declarations
remain producer/trust premises. Casts, pointer arithmetic, real loaded
pointers and mutable values still need their own proof. The guest checks
metadata; it does not execute the source functions or BPF bodies. No verifier
rule, code tier or ordinary call-path instruction changes. This supplies no
new formal theorem or whole-image gain. Physical IRQ, reference and complete
lifetime derivation remain open, as does MEASURE's matched program-context
comparison. The coordinator owns the hourly full suite.

Conclusion: builtin address/dereference round trips now retain the original
resource identity, while their final use still determines whether pointer
stability is established. Focused unit and real KVM controls pass.
