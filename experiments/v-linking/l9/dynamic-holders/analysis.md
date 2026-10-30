# Dynamic private callbacks and publication leases

Question: can a republished source holder use its existing stores to install
private callbacks without patching those callbacks, and can a detached
publication release its original module while the callback graph stays safe?

Setup: real KVM runs Linux 7.1.8 from archived kernel `da9bb376`, the pending
synchronous mapping input and the lease changes published in the kernel commit
recorded in `config.json`. This is a prepared diagnostic image, not the current
whole-image build. Ubuntu Clang/LLVM 18.1.3 builds the source version and matching
module. Kernel and module BTF use the distinct prepared pahole v1.31 binaries
recorded in the config.

The Native fixture allocates an object and calls an initializer that stores its
methods. Its callback functions have no patchable entry. The initializer has
Linux's normal ftrace entry. Component discovery attaches the callbacks as
private members of the initializer holder; a changed callback selects that
holder through the existing shared-member path. Source preparation adds no
static table binding for these dynamic objects. A linked source executable
supplies entry/debug properties, using ordinary fentry calls and stock objtool
mcount metadata. No padding or reserved entry is added.

The normal verifier rejects the initializer's argument/write-authority
contract. The existing image loader preserves that failure and retries the
same compiled body in the trusted tier. Guest program information reports
trusted eBPF. This is not verified execution. The holder's original stores
write private BPF function addresses into the object's original fields, and
Native calls through those fields reach the private source implementations.
No owner handoff, extra dispatcher or callback instrumentation is installed.

The first execution changed the methods correctly and restored new objects
after detach, but final module removal failed. Releasing only the journal's
source lease also left a module reference. The ordinary tracing loader had
retained an attachment target and unused trampoline for the component program.
The final change keeps prototype BTF, leaves actual Native imports under their
existing BPF references, and gives the journal ownership of its publication
source. After restoring the entry and draining source frames, the journal
releases that source lease independently of escaped replacement code. The
existing address-taken-code retention guard remains in place.

The final guest holds an object across the image owner's detach and exit.
Its private methods still execute. A newly opened object uses the original
Native methods. Closing both objects permits ordinary module removal.

| Control | Result |
|---|---|
| Source discovery retains dynamic callbacks in the initializer holder | Pass |
| Changing a private callback compiles its holder through the existing source path | Pass |
| Normal verifier result retained honestly | Rejected; trusted retry executes |
| Native callback entries remain unpatchable | Pass |
| Holder uses its original ftrace entry | Pass |
| Object fields call the private source implementations | Pass |
| Existing object keeps callable private code after detach and owner exit | Pass |
| New object uses original Native methods after detach | Pass |
| Module release before separating attachment/source leases | Fail |
| Module release with both lease fixes | Pass |
| Existing verified per-view table transaction and rollback | Pass |
| Native-ABI context and compiler/library controls | Pass |

Raw passing execution is `results/autobind-l9/dynamic-holder-unbound-kvm/`.
The earlier release failures remain under `dynamic-holder-retry-kvm/` and
`dynamic-holder-source-lease-kvm/`; neither is reclassified as a pass. The
verified table regression is `unbound-table-regression-kvm/`. Unit evidence is
in the logs listed in the config. A stale Native-context unit fixture was
updated to include the actual trusted flag and diagnostic macro.

Limits: address-taken BPF graphs remain conservatively retained. This does not
prove their eventual reclamation or a complete live-object inventory. The
control uses a global holder entry link and source fixture, not per-container
selection on every dynamic object. It does not solve the pre-initialized
work/timer case: the full real-path acceptance workload still lacks deferred
origin inheritance. The mapping activation stays uncommitted. No whole-kernel
instruction proof, coverage measurement or performance measurement was run.

Conclusion: existing holder stores can carry private trusted eBPF callbacks
without separate callback entry patches. Publication-target leases no longer
unnecessarily pin the original module after detach, while escaped code remains
retained. Complete dynamic rebinding, graph reclamation and deferred inheritance
remain open before L9 can finish; L5 follows L9.
