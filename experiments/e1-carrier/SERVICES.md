# E1 to L1 route integration contract

`kernel/kernel/ebpfos/services.c` implements generic effects keyed by a stable
object handle. Its native API is declared in `include/linux/ebpfos_services.h`.
The route owns one `ebpfos_effect_handle_get(handle)` reference from attach
through detach and calls `ebpfos_effect_handle_put(handle)` after removing
fasync registration and draining active operations.

For each synchronous, sleepable provider call, the native file-ops route calls
`ebpfos_effect_scope_enter(handle, file, iter, table)` around
`ebpfos_fops_route_call` and `ebpfos_effect_scope_exit(scope)` afterward,
including every error path. The dispatch function does not need to know the
file or iterator. The
scope admits kfunc effects only for its exact handle and current task; its
iterator is the caller's live `iov_iter`; `table` is non-null for a poll
invocation. An unmatched lock is released at
scope exit and reported as `-EPROTO`. The route must propagate that error.
Nested calls on one task restore the preceding scope.

The 13 BPF kfuncs cover lock/unlock, wait-sequence/wait/wake/poll, bounded iterator
copy in both directions (up to 256 bytes per call), pending signal/signal,
fasync notification, and logical handle reference get/put. Native poll and
fasync registration functions attach a file to one of eight generic event
slots or the handle's fasync list. Waiters observe a sequence, drop the
component lock, wait for a change, then recheck the condition in BPF. The
copy kfuncs accept verified BPF stack buffers; the component copies between
those buffers and its arena. No kfunc dereferences an arena offset. Logical
ref get/put tells the component when its object reaches zero references;
native handle pins separately keep the service object alive. Destruction
notifies poll registrations and waits for RCU readers before freeing queues.

The kfunc set is restricted to admitted, sleepable syscall components. The
effect scope is required at runtime. The services are per effect kind and
contain no pipe-specific operation. The E1 regex harness now uses the native
route and persistent arena state for read/write/poll/release replay against a
Linux pipe. The KVM evidence and remaining scope limits are in `README.md`.

The verifier-facing declaration is
`include/linux/ebpfos_services.h:ebpfos_effect_kfunc_allowed(u32 btf_id)`.
It checks the same BTF ID set registered for the 13 effect kfuncs.
Registration filters for admitted, sleepable syscall components, and every
invocation additionally requires a matching effect scope.

R named the registered set `ebpfos_l1_services` in kernel `e5f1ed9f6`.
Kernel `4943fb9f8` admits ordinary component BTF and delegates upstream
kfunc decisions to the stock program-type registry; the L1 set still limits
its own effect imports. The next KVM attempt stopped on L1's exact frozen
ARRAY-map rule before instruction analysis. An arena map cannot satisfy
that rule, and package admission currently measures exactly one frozen
ordinary map. A safe arena resource model is needed before a provider can
own persistent arena pipe state.

R's `3edb90a78` route uses the caller's live iterator within the effect
scope. E1's single-handle entry keeps its synthetic pipe state in the leased
arena across calls; the admitted route executes it in the KVM differential
run reported in `README.md`.
