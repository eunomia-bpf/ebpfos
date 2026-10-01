# Lane R status

- API header `runtime/include/ebpfos_runtime.h` committed as `b7449f1`.
- Userspace control library is in progress; it is a mirror, not the live data path.
- Kernel substrate inspected: `bpf_ebpfos_executor_root_call` pins a binding
  under RCU, and publication atomically swaps the bundle and retires old
  bindings. The root currently has one global active slot keyed by one
  `object_id`; its call kfunc is restricted to admitted BPF meta callers.
- Kernel route requirement (E3 owns its new route files; coordinate with K):
  expose a policy-free native kernel dispatch function for a
  kernel object boundary, taking `(handle, role, method, typed frame)` and
  reusing root lookup, import/contract checks where applicable, binding
  invocation enter/exit, and retry after retirement. Route multiple stable
  handles to separate immutable bundles with per-handle compare-and-publish.
  Reuse `component_graph.c`'s gate/engage/wait-drained/abort primitives to
  quiesce live calls before export and migration; userspace diagnostic locks
  do not quiesce kernel calls. Preserve the verifier and add no per-subsystem
  hooks. E3's pipe `file_operations` must call this generic entry with its
  stored handle.
- Host diagnostic: `tests/component-runtime/check.sh` passes 100,000 calls,
  V1→V2 state migration and V3 import-fault rollback; this is not KVM evidence.
- 4-vCPU KVM diagnostics pass on `kernel-K-substrate` image:
  `results/kvm-test-20261001T0810Z/` (runtime control, real component call,
  no-op rejection; Linux 7.1.8-00108-gdea06cf1fbbe-dirty). This does not
  prove live kernel object replacement.
- Next: run real KVM V1/V2/faulting V3 oracle after the kernel route/gate lands.
- Current KVM blocker (`results/kvm-test-20261001T083549Z/`): reduced kernel
  rejects publisher kfunc at verifier load. `services.c` is concurrently
  uncommitted by E3; its `ebpfos_effect_kfunc_filter` rejects all non-provider
  syscall programs without first checking whether `id` is in its own effect
  kfunc set. BTF applies hook filters to the entire syscall hook, including
  executor-root publisher kfuncs. Filter must return 0 for IDs outside its
  effect set. Do not relax verifier admission.
