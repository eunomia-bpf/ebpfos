# Source-image table publication

Question: can the existing source-image transaction publish callable table
methods without native text patches or an operations-owner handoff?

Setup: real KVM runs Linux 7.1.8 from kernel `da9bb376` plus the uncommitted
synchronous mapping backend. Clang/LLVM 18.1.3 builds the matching module and
compiled scalar callbacks. The module uses `V_OPS_NO_ENTRY` and
`V_OPS_NO_OWNER`: its original callbacks have no patchable entry, and its open
path assigns the original table directly. It calls no operations-owner API.
The distinct prepared pahole v1.31 binaries, source inputs and compiler modules
are recorded in `config.json`.

The existing `compile_components` path cuts the source members, passes them
through the shared load driver and component packager, and prepares the image.
The fixture catalog supplies the field bindings; automatic discovery of all
holder bindings is outside this control. The image loader submits the resulting
callbacks to the normal verifier, which accepts them as verified eBPF. The
Native fixture supplies the original behavior as a separate control.

Image preparation now carries table fields alongside the text-entry plan.
An explicit table-only entry is loaded without requesting a native text patch.
The image owner shares each original table map across component objects, keeps
the program and map descriptors resident, and publishes them in the existing
transaction. Its map layout and value preparation use the same helpers as the
component library in `btf_slots.h`; there is no second table-layout loader.
No source instrumentation, padding or reserved entry is added.

| Control | Result |
|---|---|
| Source compilation retains table-only field bindings through image preparation | Pass |
| Existing shared-member source selection | Pass |
| Real ELF/libbpf component and BTF-path controls | Pass |
| Source-compiled callbacks load in the kernel's verified tier | Pass |
| Fields from separate objects publish through the same original table | Pass |
| Original callbacks have no patchable entry | Pass |
| Selected execution preserves the original table address | Pass |
| Detach restores the original callback behavior | Pass |
| Missing field fails before publication and workload execution | Pass |
| Conflicting replacements for a field fail before publication and workload execution | Pass |
| Existing component table update and rule rollback controls | Pass |
| Final module release | Pass |

The final raw run is `results/autobind-l9/image-table-conflict-kvm/`.
`image-table-source-kvm/` retains the first run through the complete source
compiler path; `image-table-component-regression-kvm/` covers the existing
component API after the shared helper extraction. Earlier direct-object runs
are diagnostics, not the source-pipeline execution claim.

Limits: this guest uses the pending synchronous mapping backend. That backend
remains uncommitted because deferred-origin inheritance fails in the broader
L9 acceptance workload. This control does not establish automatic whole-image
holder discovery, private callback equivalence across distinct holders, layout
migration, or the complete ext4/socket/scheduler/workqueue requirement. The
existing AOT exporter still exports code without publishing tables. No whole-
kernel instruction proof, coverage measurement or performance measurement was
run.

Conclusion: the shared source-image path can now publish verified table methods
through a per-view transaction without native text targets or owner handoff.
The compiler's holder/table discovery can use this path; L9 still requires that
integration and compliant deferred-origin inheritance.
