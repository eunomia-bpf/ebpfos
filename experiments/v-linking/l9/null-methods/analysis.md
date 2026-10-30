# Bind empty callback fields through exact component entries

Question: can a NULL function-pointer field bind a component method through
its existing BTF prototype without an old native callback symbol?

Setup: the existing automatically discovered nested union holder supplies the
source methods and all binding paths. Its original Native table now contains
NULL callbacks, with the ordinary optional-callback check in the Native
fixture. The source version supplies the selected implementations. The Native
owner assigns the original table directly and calls no owner API. Callbacks
have no patchable entries. The callback FUNC names are also absent from the
module BTF; original ELF symbols, table storage and field prototypes remain.
Exact compiler, kernel, encoders, inputs and real KVM commands are in the config.

The baseline loads the methods as verified eBPF but fails publication because
NULL has no old text symbol. The existing source packager now retains each
load root's exact source callable in a BTF declaration tag. For a NULL original
field, the existing kernel publisher resolves that source name among the
loaded globals and applies the same native field ABI, independent proof,
argument/context and retained-graph checks. No native function annotations
are inferred from the source name. Source identity uses exact function names;
native aliases remain a separate domain. A metadata-only unit control covers
a peer whose native alias equals the requested source name.

Populated fields retain their existing native-symbol binding. Older objects
without the new root tag still work on those fields. Missing or unknown source
identity for an empty field is a cold publication failure after compilation,
verification and JIT. The tag grants no proof and selects no function merely
because its prototype matches. No wrapper, resolver call, metadata store or
check is added to an ordinary call path.

| Control | Result |
|---|---|
| Earlier publisher with NULL original callbacks | Publication failure after verified loads |
| Image and component loading across declared union fields | Verified eBPF |
| Native fields before selection | NULL |
| Selected callbacks on an existing handle | Expected behavior; original table address |
| Detach | Native NULL fields restored |
| Missing or wrong source-entry metadata | No publication or workload execution |
| Invalid fields and conflicting bindings | No publication or workload execution |
| Legacy unmarked objects on populated fields | Regression passes |
| Module release | Pass |
| Root-tag ownership and renamed source symbols | Pass |
| Source names versus native aliases | Separate |
| Metadata-only changes | Executable sections unchanged |

The real KVM output is under `results/autobind-l9/null-method-final-kvm/`.
The control observes the actual pointer state as well as method results, so
Native fallback values cannot stand in for selected compiled execution.
Source and metadata controls compare actual executable section bytes.

Limits: this proves scalar methods in immutable Native table storage. It does
not establish writable-object mappings, whole-image completeness or the full
ext4/socket/scheduler/workqueue acceptance result. Deferred-origin inheritance
still fails: already initialized shared work carries its callback and pool,
but no implemented carrier preserves the submitting view across rollback.
No source-capture or worker-enter/leave protocol was added. Mutable per-object
choices and complete graph reclamation remain open; escape-retention checks
stay. L5 follows completion of L9.

Conclusion: empty function-pointer fields can bind exact selected source
callables through the existing operations-map publisher and per-view path.
The ordinary Native dispatch stays unchanged, and all callable safety checks
remain cold.
