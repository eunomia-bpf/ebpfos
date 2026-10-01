# L1 restriction audit

Scope: eBPFOS-specific admission, syscall-program, verifier, and executor-root
rules in the pinned kernel. “None” means the rule adds no safety beyond the
stock BPF verifier and the L1 state lease. Rows marked pending are removal work,
not a reason to keep the restriction. E1 owns the state-lease and measurement
edits already in progress; R owns the other rows.

| Restriction | Where | Safety property, or none | Action |
| --- | --- | --- | --- |
| Only privileged control can activate policy, seal grants, and publish | `ebpfos/core.c`, `admission.c`, `executor_root.c` | Privilege: untrusted callers cannot replace a kernel object's implementation | Keep |
| Policy capability/effect ceilings and non-increasing authority on replacement | `admission.c`, `executor_root_source_validate` | Privilege: a replacement cannot gain undelegated effects | Keep |
| Provider is a verifier-accepted sleepable syscall component; native route accepts only that use | `bpf/syscall.c`, `executor_root.c`, `fops_route_dispatch.c` | Privilege: only admitted call providers reach the native object boundary; sleepable services need sleepable context | Keep |
| Provider kfuncs must be in the registered L1 service set; meta kfuncs must be executor-root controls | BTF kfunc sets, `bpf/verifier.c` | Privilege: arbitrary kernel functions do not become component effects | Keep |
| Direct `BPF_PROG_TEST_RUN` of a component or unadmitted meta program is refused | `bpf/syscall.c:bpf_prog_test_run`, `kern_sys_bpf` | Epoch atomicity: direct entry bypasses the handle gate and could mutate live state during migration | Keep |
| Attaching to a component, and binding extra maps after load, are refused | `bpf/verifier.c:check_attach_target`, `bpf/syscall.c:bpf_prog_bind_map` | Epoch atomicity and state exclusivity: neither path may create a second entry or untracked state reference | Keep |
| Component frame is exactly 304 bytes; input half is read-only and output half writable | `bpf/syscall.c:syscall_prog_is_valid_access`, `bpf/verifier.c:check_ebpfos_component_ctx_range` | Memory safety: a provider cannot overwrite caller arguments or cross frame bounds | Keep |
| Atomic stores through `PTR_TO_CTX` are refused | `bpf/verifier.c:atomic_ptr_type_ok` | Memory safety: stock verifier excludes atomics on context pointers; this is not an eBPFOS-only rule | Keep stock rule |
| Meta manifest map is read-only to its program and immutable after admission | `bpf/verifier.c:check_ebpfos_meta_map`, `check_map_access_type`, `check_helper_call` | Privilege: publisher/import authority cannot change after its program was admitted | Keep |
| Meta programs may call only `map_lookup_elem`; providers get no ordinary scalar helpers | `bpf/syscall.c:syscall_prog_func_proto` | None for safe scalar/map helpers; privilege for `sys_bpf`, symbol lookup and kernel reads | Admit ordinary safe helpers, retain dangerous-helper exclusion (R) |
| Meta programs cannot call their own BPF functions | `bpf/verifier.c:add_subprog_and_kfunc` | None: the stock verifier checks subprogram calls | Remove (R) |
| Component and meta programs cannot define exception callbacks | `bpf/verifier.c:add_subprog_and_kfunc` | None: the stock verifier checks callback entry and types | Remove (R) |
| `BPF_PSEUDO_BTF_ID` is refused in component/meta programs | `bpf/verifier.c:check_bpf_code` | Privilege: it can introduce pointers to kernel BTF objects outside the L1 effect interface | Keep |
| Provider state must be one exact frozen ARRAY map or mapless | `bpf/verifier.c:__add_used_map`, `check_ebpfos_component_resources`, `admission.c` | None for shape/count/freeze; the exclusive lease is the property that matters | E1 replaces with lease |
| Other BPF programs, userspace writes/mappings, and externally reachable references to leased state are refused | `bpf/syscall.c`, `admission.c:ebpfos_map_owner_matches` | State exclusivity: only the active provider can mutate its private state | Keep lease (E1) |
| Program-image, initial-map and descriptor-content hashes; predecessor digest/version ceremony | `admission.c`, descriptor fields | None: an unsigned self-declared hash does not make an unsafe program safe | E1 removes measurement checks; R audits remaining predecessor use |
| Exact instruction-count/profile and extra descriptor verifier-budget checks | `admission.c:ebpfos_check_program` | None where the stock verifier already enforces the limit; policy quotas may still bound resource use | E1 audits duplicate checks |
| Meta manifest requires one exact frozen ARRAY map | `bpf/verifier.c:check_ebpfos_meta_map` | Privilege: the kernel reads a fixed layout and the program cannot rewrite admitted authority | Keep until a different immutable manifest carrier exists |
| Publisher manifest repeats content/contract digests of grant descriptors | `executor_root.c:ebpfos_executor_root_manifest_validate` | None for self-declared hashes; role type, schema and authority must still match the admitted grant | Remove redundant hashes (R, after E1 admission change) |
| Replacement bundle must have the same role count and same role set | `executor_root.c:ebpfos_executor_root_source_validate` | None: the immutable bundle swap and removed-binding retirement already handle additions/removals | Remove (R) |
| Publish request bounds, distinct role IDs and per-handle compare-and-publish | `executor_root.c:request_size`, `prepare`, `commit` | Memory safety and epoch atomicity: finite allocation, unambiguous routing and one pointer-swap cutover | Keep |
| Per-handle gate, binding lease, old-binding retirement and rollback before commit | `component_graph.c`, `executor_root.c` | Epoch atomicity: old calls drain; a failed migration leaves the old bundle callable | Keep |
| One global active slot | Replaced by `executor_root.c` per-handle xarray | None; already removed in `b19450ad7` | Done |
| Package signature requirement | eBPFOS admission | None; already removed by lane K. Optional stock BPF signatures are outside L1 admission | Done |
