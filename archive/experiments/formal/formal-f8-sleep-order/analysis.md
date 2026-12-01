# Sleeping obligations at their source point

Question: does a source sleeping obligation see the resource state at its
original CFG point, including when its diagnostic compiles to no instructions?

The preceding producer retained sleeping markers only at function scope. Its
certificate put the sleep precondition at entry. A focused IRQ-enabled control
therefore accepted a marker under a spin lock. This is a reproduced certificate
error, not evidence that the complete previous source-admission path accepted
an unsafe Linux function.

The existing source producer now places each collected context marker in the
original CFG. For a macro spanning blocks, the selected point dominates its
matching expansion. A call inside a macro retains its exact token position,
so an earlier acquisition in the same expansion stays earlier. The existing
resource summary emits the sleep action there
and no longer copies it to entry. A marker without an ordered point leaves an
unresolved obligation. Conditional markers keep their unresolved status. Source
instructions, verifier rules and ordinary execution paths are unchanged.

Setup: [config.json](config.json) records Clang/LLVM 18, the retained Linux KVM
image and current shared compiler/checker modules. The purpose-built source
uses compiled-out `might_sleep` and an empty inline-style `might_fault`, with
explicit primitive lock-effect declarations. These declarations are Native
trust premises. Tests derive certificates for a known IRQ-enabled task state
and pass them through the existing C context checker. The KVM runner executes
that same checker on the generated metadata; it executes no unsafe function,
real sleep, lock operation or BPF body. Prepared source/control inputs stay in
`/workspaces/VERIFIER-inputs/build/f8-sleep-inputs`.

| Focused check | Result |
| --- | --- |
| Preceding IRQ-enabled certificate, marker under spin lock | Incorrectly accepted; regression retained |
| Marker before acquisition or after release | Accepted |
| Marker under a held spin lock | Rejected at the source point |
| Empty `might_fault` source call under lock, directly and inside a macro | Rejected at the source point |
| Conditional marker | Remains unresolved |
| Legacy facts without ordered marker positions | No completed certificate inferred |
| Source and existing context-requirement unit controls | Pass |
| Metadata production versus ordinary LLVM bodies | Unchanged |
| Actual C checker on generated certificates in KVM | Pass |
| Production plugin and derived-obligation tool build and focused control | Pass |

[Results](results.csv) records raw evidence under `results/verifier-f8-sleep/`.
The maintainer owns the hourly full suite; this workstream runs focused checks.

Limits: source bindings alone do not prove a task entry's IRQ state. This
experiment selects an explicit IRQ-enabled certificate to test marker order;
it does not establish whole-image admission or context parity. Unmatched macro
shapes, conditional diagnostics, unavailable bodies and unknown resource
aliases remain obligations. IRQ-save/restore and reference/lifetime derivation
remain separate F8 work. Existing compiler/verifier IRQ-token semantics will
be reused rather than reimplemented in a second checker.

Conclusion: sleeping obligations now retain their original resource state in
the supported source certificates. Focused unit and KVM controls demonstrate
the correction without adding executable checks or weakening verification.
