# L1 restriction audit

Safety comes from the stock BPF verifier, root-controlled admission/publish,
and the L1 state lease and epoch gate. An eBPFOS-only rejection stays only when
one of those L1 operations needs it. “None” means the rule adds no safety beyond
that base. The action column tracks removal; E1 is changing the lease and
state-map rules, while R changes dispatch and publication.

| Restriction | Where | L1 safety property or none | Action |
| --- | --- | --- | --- |
| Root-controlled admission and publish | `ebpfos/core.c`, `admission.c`, `executor_root.c` | Privilege: only root changes a live kernel object | Keep |
| Component provider uses a verified, sleepable syscall program | `bpf/syscall.c`, `executor_root.c` | The native route invokes this program type in a sleepable context | Keep |
| Provider effects are registered in the L1 kfunc set | `ebpfos/services.c`, BTF registration | The set defines the L1 effect interface; stock verifier checks calls | Keep |
| Component call-frame bounds and read-only input | `bpf/syscall.c:syscall_prog_is_valid_access`, `bpf/verifier.c:check_ebpfos_component_ctx_range` | Memory safety: a provider stays in the typed frame and cannot overwrite arguments | Keep |
| Atomics through `PTR_TO_CTX` fail verification | `bpf/verifier.c:atomic_ptr_type_ok` | Stock verifier rule, not an added eBPFOS restriction | Keep stock rule |
| Exclusive state lease excludes other BPF programs and userspace writes/mappings | `bpf/syscall.c`, `admission.c:ebpfos_map_owner_matches` | State exclusivity across calls and migration | Keep lease (E1) |
| Per-handle quiesce, in-flight lease, retirement and abort | `component_graph.c`, `executor_root.c` | Epoch atomicity: migration drains calls and abort restores the old epoch | Keep |
| Bounded publish request, distinct roles and compare-and-publish | `executor_root.c:request_size`, `prepare`, `commit` | Memory safety and epoch atomicity | Keep |
| Policy capability/effect ceilings and non-increasing authority | `admission.c`, `executor_root_source_validate` | None: root publishes and the L1 kfunc set bounds available effects | Remove (R after E1 lease lands) |
| Component `BPF_PROG_TEST_RUN` refusal | `bpf/syscall.c:bpf_prog_test_run`, `kern_sys_bpf` | None: test-run callers already hold BPF privilege; it is a diagnostic entry | Remove (R after E1 lease lands) |
| `BPF_PSEUDO_BTF_ID` refusal | `bpf/verifier.c:check_bpf_code` | None: stock verifier checks BTF references | Remove (R after E1 lease lands) |
| Separate component attach-target and `BPF_PROG_BIND_MAP` bans | `bpf/verifier.c:check_attach_target`, `bpf/syscall.c:bpf_prog_bind_map` | None as separate rules; the state lease must exclude every foreign state reference | Fold into lease (E1/R) |
| One exact frozen ARRAY map, at most one map, map/image hashes and repeated measurements | `bpf/verifier.c`, `admission.c` | None: the exclusive lease is the state safety rule; verifier checks programs | E1 replaces with lease |
| Signed/policy provenance, predecessor hashes and version ceremony | `admission.c`, descriptor fields | None: unsigned self-declared identities do not prove safety | Remove (R after E1 lease lands) |
| Meta program type, manifest maps, read-only/frozen manifest rules, helper/subprogram bans and publisher/import digests | `bpf/syscall.c`, `bpf/verifier.c`, `admission.c`, `executor_root.c` | None: direct root ioctl publication and verified callers replace this control path | Replace with direct privileged publish, then delete (R) |
| Extra exact instruction/profile/stack limits in descriptors | `admission.c` | None beyond the stock verifier | Remove (R after E1 lease lands) |
| Replacement must retain the same role set and self-declared contract hash | `executor_root_source_validate` | None: atomic bundle swap can add or retire roles | Remove (R after direct publish) |
| One global active slot | Old executor root | None; already replaced by per-handle xarray in `b19450ad7` | Done |
| eBPFOS package signature | Old admission | None; lane K already removed it | Done |

The ordinary syscall-program helper set must come from the stock verifier;
eBPFOS adds no second helper policy. Direct publication carries admitted FDs,
role IDs, handle and expected/next epoch in a privileged ioctl argument.
