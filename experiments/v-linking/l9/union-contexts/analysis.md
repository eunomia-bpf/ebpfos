# Keep union callback load contexts tied to their source functions

Question: does an automatically discovered union holder keep a callback
verified when incompatible field views precede its matching load prototype?

Setup: the existing source and native-module fixtures put callback arrays in
an anonymous union. Compatible aliases overlap the original methods; void
callback views appear before and after them. The holder catalog, contained
paths and private source methods come entirely from the existing reader.
The existing component compiler builds those methods as eBPF. The module uses
its original table directly, with no owner API or patchable callback entries.
Only the callback names in its BTF are changed for the missing-FUNC control;
original symbols, executable sections, table addresses and field prototypes
are retained. The matched Linux kernel, encoders, compiler, guest inputs and
commands are in `config.json`.

The baseline KVM run selects the first field view as a load context. Its void
prototype does not describe the named scalar source function. The normal
verifier rejects that context, and the existing automatic loader retries in
the trusted tier. The callbacks execute and rollback correctly, but the tier
assertion exposes the lost verification. That raw failure is retained.

Both loaders now prefer a declared field prototype whose layout matches the
already named source function. The image loader examines its existing method
bindings; the component loader examines the fields supplied for that member.
Neither searches for an export by prototype. Native name aliases still choose
an exact callable identity. If no layout matches, the original fallback still
reaches the ordinary verifier/JIT; layout preference refuses no function.
Publication still checks the actual original callback symbol, complete ABI,
proof, argument/context requirements and graph retention.

The existing kernel layout comparison now lives in `function_layout.h` and is
shared with both loaders and source ABI planning. The compiler's duplicate
recursive layout comparison was removed. Its existing entry interface calls
the shared implementation. Kernel publication behavior is unchanged; the
kernel helper named `btf_type_is_struct` already includes unions. An earlier
continuation note mistook that name for a missing union branch; the experiment
found and fixed the actual load-context problem instead.

| Control | Result |
|---|---|
| Earlier loader with an incompatible union view first | Reproduced trusted-tier fallback |
| Automatic holder and callback-path discovery | Pass |
| Image and component loading across declared union views | Verified eBPF |
| Load receipts with native-name and cached-ID hints | Matching actual field prototypes |
| Resident native FUNC route | Regression passes |
| Existing handles and original table addresses | Correct selected behavior |
| Detach | Native behavior restored |
| Invalid fields and conflicting bindings | No publication or workload execution |
| Bare-prototype tracing attachment | Rejected before a trampoline exists |
| Module release | Pass |
| Shared layout comparison and existing ABI/context contracts | Pass |
| Native and compiled executable sections | Unchanged |

Focused unit logs and real KVM output are listed in the config. The component
control consumes every field from the same discovered catalog, including
incompatible views and overlapping aliases. Expected method context comes
from the actual provider BTF. The legacy component control also passes with
resident native FUNC records. No ordinary kernel call path gains an
instruction, check, wrapper, padding or source capture.

Limits: this is a scalar source fixture, not whole-image completeness or the
full ext4/socket/scheduler/workqueue acceptance result. Exact layout is a
load-context preference, not a proof of a function body or a general native
ABI implication rule. The synchronous per-view backend remains uncommitted
while deferred-origin inheritance fails. Mutable object choices and complete
graph reclamation remain open; the existing escape-retention check stays.
L5 follows completion of L9.

Conclusion: overlapping BTF union views no longer force a named callback into
the trusted tier when a matching declared field is available. The same cold
layout implementation now serves planning, load-context selection and kernel
publication, with verifier/JIT and exact callable checks unchanged.
