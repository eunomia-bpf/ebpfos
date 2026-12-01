# Every resource in a source context tag remains an obligation

Question: does the BTF-tag source reader retain the same resource list as
Clang's semantic context annotations, without discarding unsupported elements?

The kernel annotation macros are variadic. Clang's semantic attributes retain
each argument, but the BTF reader treated the whole payload as one declaration
name. A focused contract using `RCU, RCU_BH` therefore lost its individual
bindings and remained unresolved. This was an incomplete source-summary path,
not evidence of unsafe Linux admission or execution.

Setup: [config.json](config.json) records Clang/LLVM 18, the current kernel
annotation header, the rebuilt existing source plugin and the retained Linux
KVM image. The common source fixture exercises exclusive/shared declarations
and a variadic shared declaration through the same producer and checker.
External primitive effect declarations remain Native trust premises.

The existing reader now binds every direct identifier in each acquire,
release, require or exclude tag. Empty and unsupported elements remain
unresolved, so retaining a valid first element cannot hide a missing duty.
Each atom is validated before declaration lookup; an empty name cannot bind
an unnamed parameter. This is an identifier-list rule, not a replacement C
expression parser. Conditional-acquire tags retain their return-path duties.

| Focused check | Result |
| --- | --- |
| Old variadic source tag | Treated as one unresolved name; regression reproduced |
| Every resource in require/exclude/acquire/release lists | Retained in source summaries |
| Semantic attributes and retained BTF tags | Matching arity and shared mode without duplicate effects |
| Caller with the complete required scopes | Accepted by existing context checker |
| Caller with only part of the required scopes | Rejected for original caller context mismatch |
| Empty list element, compound spelling or empty name with unnamed parameter | Remain unresolved |
| Plain versus observed LLVM and annotation-enabled versus suppressed bodies | Unchanged |
| Focused source/context unit and generated-certificate KVM controls | Pass |

[Results](results.csv) records raw evidence under
`results/verifier-f8-resource-lists/`. The separate empty-name control ran
after the new plugin finished rebuilding; it is not a before-fix reproduction.
Reusable source inputs and guest checkers remain in
`/workspaces/VERIFIER-inputs/build/f8-resource-list-inputs`.

Limits: compound C expressions and pointer aliases still need source value-flow
binding. A shared context fact supplies no exclusive write authority, and the
held/not-held model does not prove all nested reader or lifetime behavior.
KVM executes the existing C metadata checker on generated certificates, not
source functions or BPF bodies. No kernel code, verifier rule or ordinary
execution path changes. Existing Lean results assume faithful source transfer;
no new formal theorem is claimed. Physical IRQ, reference and complete
lifetime derivation and MEASURE's matched program-context parity remain open.
The maintainer owns the hourly full suite; this workstream ran focused tests only.

Conclusion: variadic identifier contracts now retain each source duty, with
no silent loss of malformed elements. Focused controls retain balanced
callers and reject partially satisfied original-entry obligations.

Related source-contract controls: [declared duties](../formal-f8-declared-contracts/analysis.md),
[shared annotations](../formal-f8-shared-context-tags/analysis.md),
[source marker order](../formal-f8-sleep-order/analysis.md), and
[compiler barriers](../formal-f8-empty-barriers/analysis.md).
