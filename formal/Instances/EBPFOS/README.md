# Mapping the calculus to eBPFOS

This is a source map, not a proof that Linux refines the calculus. The Lean
proofs quantify over component bodies and admitted switch schedules. The
locations below must discharge their premises before a concrete kernel run
can be called an instance. Several do not yet do so. No compiler, verifier,
JIT, kernel call path or runtime check is added by this development.

## Rules and mechanisms

| Lean rule or definition | eBPFOS source and mechanism | What remains to connect |
|---|---|---|
| `Component`, `Version`, `Provider`, entry footprint | [discovery/image.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/discovery/image.cpp) forms component records; [component_link/link.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/component_link/link.cpp), `ComponentPlan`, resolves imports and type versions; [component_version.c](https://github.com/eunomia-bpf/ebpfos/blob/main/runtime/link/component_version.c) opens and loads members. | Complete source/inline/indirect-call closure is an obligation, not a consequence of grouping. Discovery explicitly emits `owned_types_complete = false` and `replaceable = false`. |
| `Scope.global`, `Scoped`, `scope_isolation` | [function_entries.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entries.c), `entry_lock`, `entry_ownership`, `entry_switch`; [operations.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/operations.c), `bpf_operations_global_prepare`. | Show that every concrete patch is in its declared logical scope and enumerate all aliases of a physical binding. |
| `Scope.process`, `Step.begin`, `Step.finish` | [views.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/views.c), `ebpfos_task_view_resume`, changes syscall selection at return to user mode; cgroup selection retains the chosen view. | The model uses a fully resolved scope table. Nearest-ancestor cgroups, nested scopes, fork/exec and interrupts need a refinement proof. Syscall support does not cover every entry kind in the calculus. |
| `Scope.object`, `ObjectBound` | [operations.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/operations.c), `ebpfos_operations_reserve`, `ebpfos_operations_resolve`, `ebpfos_operations_owner_put`, `ebpfos_file_view_open/free`, retain creation-time selection and the bound map. | Model allocation, transfer, destruction and generation draining; prove all object creation/delegation paths use the binding. The current core treats existing object scopes as fixed. |
| `Command`, `execute`, `Step.action` | [verifier.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/bpf/verifier.c), `check_component_field_authority` and typed memory checks; compiled bodies perform the source loads/stores directly. | Connect machine addresses, typed pointer/lifetime facts and source function identities to the abstract address and body relation. The model does not prove memory safety or source lowering. |
| `Step.publish`, `applyPatch`, `undoPatch` | [function_entries.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entries.c), `entry_tables_apply`, `entry_tables_publish`, `entry_tables_undo`, `entry_apply`, `entry_switch`, `bpf_entry_link_update`; [operations.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/operations.c), `bpf_operations_global_publish/undo`. | Atomicity and inverse laws of the machine-code/table transactions need a refinement argument. Failed inverse application can poison the concrete journal; Lean's exact-recovery result assumes a successful valid inverse. |
| `Step.retire`, `Unreferenced` | [function_entries.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entries.c), `entry_quiescent`, `entry_retire_work`, `entry_release_work`; [function_lifetime.h](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_lifetime.h), `ebpfos_code_quiescent`, scans running/sleeping/interrupted frames after grace periods. | Establish that every reachable code/data reference is covered. The proof's stack map is ghost state, not a proposed per-call counter. |
| `RegistryStep.begin`, `iterate`, `activate`, `ResolutionMatches` | `ComponentPlan` in [component_link/link.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/component_link/link.cpp) checks dependency/type resolutions; `bpf_entry_link_update` in [function_entries.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entries.c) prepares before locking and compares expected programs/tables under `entry_lock`. | These are partial counterparts. An expected-target comparison is not a general validation of every callee/type dependency captured during preparation. The full scoped dependency lease registry is open in the implementation. |
| `RegistryStep.leave`, `remove`, `abort`, `publish`, `DependentsGone` | `entry_release_work` restores bindings and waits before freeing; retained generations preserve executable ownership. The entry/table journal provides rollback. | General dependent-before-provider withdrawal, including callbacks, shared helpers and every recorded registration, is not established by an address ownership lock. |
| `Episode.own`, `Episode.other`, `episode_recovery` | Saved entry generations and `bpf_operations_global_update.before/after` provide inverse material; `entry_ownership` excludes overlapping journals. | Prove complete effect enumeration and either disjointness or the required inverse/foreign-effect commutation. No theorem here assumes ordinary heap writes are rolled back. |
| `SystemStep.thread`, `link`, `lifecycle` | The code above shares entry/table selection between cold publication and thread entry. | The coupled Lean system is proved; a source-to-system simulation of the runtime remains open. |
| `PhysicalStep.ordinary`, `direct_memory` | Standard field relocation uses [libbpf.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/tools/lib/bpf/libbpf.c); the compiler retains direct memory operations. | Relate actual CO-RE/native relocation and decoded field offsets to the model's address bijection. |
| `PhysicalStep.epoch`, `migrate` | [function_entry_epoch.h](https://github.com/eunomia-bpf/ebpfos-linux/blob/main/kernel/ebpfos/function_entry_epoch.h), `entry_epoch_apply`, `entry_epoch_update`, `entry_epoch_undo`, implements a stopped private native population transaction. | The concrete path is a staged native fixture, not the general verified BTF migration generator. NMI users and the transaction's own code are excluded by its source contract. Complete populations, general shared layouts and first-access migration are open. |

## Static premises and their checks

| Lean premise | Check that must discharge it | Current limit |
|---|---|---|
| `StaticConditions.writeAuthority` | [effects/source_effects.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/effects/source_effects.cpp), [effects/field_writes.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/effects/field_writes.cpp), [effects/field_authority.h](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/effects/field_authority.h), followed by `check_component_field_authority` before admission. | The certificate is indexed by version **and source function**, not merely by component name. Group membership cannot grant another function's writes. Completeness and extraction correctness are not mechanized. |
| `StaticConditions.sharedEffects`, `CompatibleState` | [effects/contract.cpp](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/effects/contract.cpp), [effects/differential.h](https://github.com/eunomia-bpf/ebpfos/blob/main/tools/componentizer/effects/differential.h) compare source-derived effects; shared-type/lock/protocol compatibility must be checked before co-running. | Effect inclusion alone does not prove `Independent`, which includes both memory and returned observations. There is no general implemented commutation checker or checked translation to Lean certificates. |
| `Provided`, resident entries and complete footprints | `entry_prepare`, BTF prototypes and program references; `ComponentPlan` import/closure and type-version checks. | Source manifest completeness, every indirect target and native exception remain obligations. `Body` is an abstract relation, not compiled eBPF semantics. |
| `Quiescent` | Task return boundaries and stack scans above, together with complete effect/entry footprints. | The core uses the conservative rule that a changed entry is not in any active operation's footprint. Global `entry_switch` permits retained old frames; those paths need an immutable-generation refinement before this core theorem applies. |
| `ObjectBound` | Creation-time operations-map retention and destruction release. | All creation sites and lifetime/reachability facts must be covered; no automatic lifetime theorem is claimed. |
| `Unreferenced` | Program/map ownership plus reliable-stack retirement and Linux's reference/RCU discipline. | Completeness of the concrete reference inventory is outside Lean. |
| `ResolutionMatches`, `DependentsGone` | Expected-generation checks, serialized entry/table publication, and a complete dependency registry. | General dependency registry and withdrawal checks remain open as described above. |
| Layout bijection and epoch quiescence | Field relocation and stopped-code epoch checks above. | A generated proof of field/default/value preservation for add/remove/rename/widen is open. The current theorem covers invertible address rearrangement. |
| Initial `WellFormed`, `RegistryWellFormed`, one binding table | Loader establishes resident targets and valid initial dependency resolution. | No initial Linux-state extraction/refinement theorem is provided. |

The static effect conditions are deliberately sufficient and conservative.
`Independent` requires observation-preserving commutation of individual
co-running commands; many correct lock-based implementations need a richer
protocol invariant to discharge it. Version trace soundness itself keeps the
original memory interleaving and needs no serializability assumption.

## Non-kernel instance

[Plugin.lean](../PluginHost/Model.lean) instantiates the bodies and static
certificates for a tenant-scoped plugin host. Tenant 10 runs version 1 and
tenant 20 version 2 of component 7. Requests overlap, emit their own version's
answer, and directly write the same shared address with identical effects.
`interleaved_execution` constructs the execution and `consistent` applies the
static soundness theorem. `swappedLayout` gives a concrete non-identity layout
with a proved inverse.

The same file also constructs a raw mid-operation switch: `mixed_live_action`
is possible, `mixed_has_no_fixed_action` proves that its provider cannot occur
under the operation's snapshot, and `unsafe_boundary_rejected` proves that
the switch fails the quiescence condition. These are checked symbolic proofs,
not claims about a deployed plugin host or a KVM execution.
