# APIC guarded callback copies

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Filter known NULL producers at a store only when LLVM proves its exact value non-NULL there; retain the filter on copy dependencies | Pending WK; APIC bindings still open | Paired compiler/source checks; KVM differential pending |

The eleven affected canonical bodies are read in place with LLVM 18.1.3.
`restore_override_callbacks` stores 19 and 26 guard the exact write/read
callbacks. Both store summaries and both APIC field summaries lose their
known-NULL flag; their unknown-write reasons remain identical. This does
not establish closed storage. Static-call initial NULL states, unknown key
updates and unknown writers still prevent APIC dispatch definitions.

The old compiler fails the new guarded-copy control. The candidate passes
both compiler suites. A focused paired check preserves targets, unknowns
and IR for eight generic fields; unrelated guards, volatile reloads and
mixed guarded/unguarded copies retain NULL. Unknown callable inputs remain
unknown. No whole-image batch or guest is launched.

[Key CSV](apic-guarded-copies-20261011.csv). Frozen inputs, commands, paired
queries and controls: `results/sc-apic-guarded-effects-20261011.tar.gz`.
