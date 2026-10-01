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
contain no pipe-specific operation. The E1 regex harness still needs a real
route context and persistent arena state before it can be compared with a
Linux pipe. The current native route calls providers for read/write only; its
release still invokes Linux, and poll/fasync are not routed. Generic methods
for those effects are needed to exercise the entire pipe object. Lane D has
started `tools/difftest`, but its component adapter and KVM runner are not yet
present; do not claim differential execution until those paths run.

The verifier-facing declaration is
`include/linux/ebpfos_services.h:ebpfos_effect_kfunc_allowed(u32 btf_id)`.
It checks the same BTF ID set registered for the 13 effect kfuncs. Lane R can
use it in the component-provider kfunc allowlist; E1 does not edit the
verifier. Registration still filters for admitted, sleepable syscall
components, and every invocation additionally requires a matching effect
scope.

R named the registered set `ebpfos_l1_services` in kernel `e5f1ed9f6`.
The E1 read/write objects also invoke upstream arena page allocation and
free; those two BTF IDs are not in the 13-effect set. The first admitted-load
KVM probe stops earlier: L1 rejects the BTF metadata needed for E1's global
`arg:arena` helpers, returning `-EINVAL` with no verifier log. Both
allowances are prerequisites to exercising the actual pipe body under L1;
they are separate from the upstream stock-verifier result.

As of R's `cedc5b87c`, `fops_route_iter` pre-copies write data into the
canonical 128-byte frame and post-copies read output. A provider using the
iterator kfuncs would consume or produce bytes twice. The route must choose
either live iterator scope with those kfuncs or bounded frame transfer. The
E1 effects-mode entry mirrors the older route frame and is a compile/load
probe only until this contract is settled.
