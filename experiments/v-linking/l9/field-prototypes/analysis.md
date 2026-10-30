# Bind callbacks from field prototypes

Question: can an operations table bind its methods when their native FUNC
records are absent, using the field prototypes and the existing per-view map?

Setup: the existing source compiler builds the nested, renamed callback table
and its private methods. The native module assigns its original table directly
and calls no operations-owner API; its callbacks have no patchable entries.
The failure control changes only the callbacks' names in the module's BTF,
leaving their native symbols, executable bytes, original table storage and
field types intact. The original compiled eBPF objects retain their exact
native export aliases. The matched Linux kernel, module, encoders, compiler,
inputs and real KVM commands are in `config.json`. This is a source-built
scalar fixture, not an ext4/socket/scheduler/workqueue acceptance result.

The earlier loader fails after the native FUNC names disappear. The shared
provider-BTF path resolver now returns a field's FUNC_PROTO as well as its
byte offset. Image and component loading use that actual prototype before a
prepared native-name or numeric-ID hint when the source method has no native
FUNC. Normal verifier and upstream JIT processing still decide the load.
SECTION's existing targetless trusted-load rule handles an invalid-field
control that supplies no usable load context; the first prepared test kernel
omitted that committed rule, and its failed run is retained.

The kernel accepts a native FUNC_PROTO as an unbound component load context.
It creates no tracing trampoline for that context and refuses attempts to
turn a bare field prototype into a concrete tracing attachment. Actual table
publication resolves the original native callback address through kallsyms,
then uses its exact name and the field prototype in the existing callable
matcher. Direct entries and methods share that matcher, including export
identity, native ABI, independent verification, argument requirements,
execution context and retained-graph checks. A resident FUNC continues to
supply its annotations and trusted ABI refinements. A missing FUNC grants no
function-level argument or context annotations. Union alternatives with an
incompatible callable contract remain cold publication failures.

| Control | Result |
|---|---|
| Earlier loader with callback FUNC names absent | Reproduced load failure |
| Image and component field-only loads | Verified eBPF |
| Load receipts with rewritten native names and cached IDs | Actual field prototypes |
| Missing native function annotations | No added argument or context permissions |
| Bare-prototype tracing attachment | Rejected before a trampoline exists |
| Resident native FUNC route | Regression passes |
| Selected callbacks on an existing handle | Expected behavior; original table address |
| Detach | Native behavior restored |
| Invalid fields and conflicting bindings | No publication or workload execution |
| Module release | Passes |
| Metadata failure control | Native executable bytes unchanged |

Raw KVM output is under `results/autobind-l9/field-proto-final-kvm/`;
focused unit, compiler-contract and build logs are listed in the config.
No ordinary kernel call path gains an instruction, wrapper, check or source
capture. The existing load-only reachability callers remain load-only.

Limits: this closes the native FUNC requirement for table-method load and
publication in the focused scalar fixture. It does not establish whole-image
completeness. The synchronous per-view backend remains uncommitted while
full L9 acceptance still fails deferred-origin inheritance. Mutable
object-specific choices and complete graph reclamation remain open. The
escape-retention check and module-release assertions remain in place. L5
follows L9; this experiment does not claim a layout-change result.

Conclusion: callback replacement can use an actual BTF field prototype without
requiring a separate native function record or owner cooperation. Exact
callable identity and the shared cold contract still govern publication.
