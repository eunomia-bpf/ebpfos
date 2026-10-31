# Constructor republication does not establish queue-origin inheritance

Question: do private callbacks installed by a republished constructor inherit
the decision of a later operation that queues a preinitialized object?

Result: they do not in the current implementation. Real KVM controls show that
the stored callbacks follow initialization, including when a different cgroup
queues the object. Requiring the selected queueing operation's callback results
fails after successful Source loading and publication. L9 remains unfinished.

Setup: use the existing generated-operations fixture, caller-chain component
image and default per-view mapping. The module's unpatchable constructor stores
private work and timer callbacks in newly initialized objects. An older object
is opened before publication. The selected cgroup queues that older object
while the rule is active, then flushes it after detach. A separate diagnostic
control creates an object under selection, shares its descriptor with a Native
peer cgroup, and queues and flushes it there before detach. The peer's new
objects and syscall behavior independently establish its Native selection.

The guest runs retained LINK Linux 7.1.8 #52, compiled with Ubuntu Clang/LLD
18.1.3. Workqueue and timer dispatch are the real Native Linux paths. The
selected constructor and callback bodies are the existing Source fixture
compiled as eBPF, not original Linux callback implementations. Their ordinary
verifier rejection is retained; the loader uses the trusted tier. The retained
compatible loader and compiler-entry protocol are unchanged. This is not a
clean-current-HEAD kernel build. Input binaries, Source probe snapshots and
commands are identified in `config.json`.

The diagnostic variant extends the existing controller for the cross-cgroup
case. Its optional required-origin expectation uses the same binary, image and
guest setup; it changes the expected result, not queueing or dispatch. The
required-origin run fails on the older object's callback result and still
releases the module. Its failure is retained as a failure, not an admission or
successful L9 result.

| Focused control | Result | Raw evidence |
|---|---|---|
| Existing Source pipeline and needed caller-path units | Pass | `results/autobind-l9/deferred-origin/focused-unit.log` |
| Earlier buffered controller | Fork duplicated observations; new diagnostic assertion fails | `results/autobind-l9/deferred-origin/before-diagnostics-kvm/` |
| Updated controller and existing constructor/lifetime KVM control | Pass; unique observations and explicit callback results | `results/autobind-l9/deferred-origin/final-kvm/` |
| Selected constructor, fresh object, queue before detach | Source callbacks survive detach | Same final guest |
| Native-initialized object queued under selection | Native callback results persist | Same final guest |
| Source-initialized object queued by a Native peer | Source callback results persist | `results/autobind-l9/deferred-origin/origin-control-kvm/` |
| Required queue-origin expectation | Fail: expected Source results, observed Native results | `results/autobind-l9/deferred-origin/required-origin-kvm/` |
| Native peer behavior, detach and module release | Pass in the existing controls; module release also passes after the acceptance failure | Same guests |

The existing controller now prints the selected, preinitialized and restored
work/timer results before checking them. Line-buffered stdout prevents a child
from flushing a copy of its parent's observations. The KVM test checks these
diagnostics and distinguishes the constructor/lifetime baseline from queue-origin
acceptance. It does not weaken a queue-origin assertion or mark the missing
behavior as passing.

In the inspected path, initialization writes the callback addresses. The Native
worker copies `work->func` into `worker->current_func` and calls it. Redirecting
the constructor alone does not rewrite an older object's callback field or
change the callbacks of an object queued from another scope. Retaining the
private graph establishes callback lifetime; it does not establish the later
queueing operation's decision.

Limits: this is a concrete counterexample and a test-diagnostic repair, not a
queue-origin fix or an impossibility proof. It does not establish arbitrary
mutable-field binding, complete graph reclamation, or the full
ext4/socket/scheduler/workqueue acceptance result. No kernel call path, capture
hook, dispatcher, writable-page copy, entry reservation or NOP padding is added.
No full suite or coverage measurement is run. L5 remains after L9.

Conclusion: constructor republication and graph retention remain useful, but
their passing controls cannot establish deferred-origin inheritance. The
remaining mechanism must carry the originating decision across the queue
boundary within the existing call-path constraints.
