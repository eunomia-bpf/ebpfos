# Keep specialized Native conventions private to their holders

Question: can an automatic component use the original Native compiler's calling
convention record to preserve arguments which a changed private body needs,
even when the original private machine function discarded them?

Setup: the shared reader already walks original Native DWARF ranges to attach
private copies to their holders. It now also retains an explicitly non-normal
calling convention from each emitted subprogram. Such a body remains private
to its holders despite having a physical stock ftrace entry. This applies to
core-style images as well as modules. It uses the original Native record,
not the changed source signature. The existing partitioner, compiler and live
mapping implementation remain the publication route; no ABI shim, entry space
or invocation check is added.

The host control compiles a private method with an unused first formal and
independent public callers. Clang marks its Native DWARF as `DW_CC_nocall`.
Linux's existing objtool records its actual fentry calls. After Native
compilation, the replacement source uses the previously unused formal.
The previous reader fails to mark this core-style private convention; the new
reader retains the body in each caller component. Existing module, ftrace and
per-view caller controls pass too.

The real KVM control uses retained Linux 7.1.8 #60 and a 2 GiB guest. The kernel
and module use Ubuntu Clang/LLD 18.1.3; replacement compilation uses the modified
upstream LLVM BPF backend. The Native module's private method really discards
the first formal and consumes the remaining value in RDI. Its public caller
still provides the stable entry. The changed source uses both logical arguments,
so republishing that caller is necessary to preserve its original call
expression. The existing automatic image pipeline compiles the caller and its
private member together. Normal verification accepts the resulting eBPF.

Publication changes the selected method result from 37 to 444, including a
direct call to the public caller; the peer method remains 49. The original
table address and original Native entry bytes remain intact. Detach restores
Native behavior and the original mapping. Missing-field and conflicting-table
attempts load their programs but fail before their workload and leave Native
behavior intact. Exact commands and inputs are retained in `config.json`.

| Focused control | Result | Raw evidence |
|---|---|---|
| Previous reader on original private convention | Fails discovery assertion | `results/autobind-l9/native-conventions/before-unit.log` |
| Native convention and caller/table discovery | Pass | Same run's `unit.log` |
| Actual discarded Native argument and private convention | Confirmed | `native-private-abi.log`, `native-machine.log` |
| Republished caller with changed private body | Verified eBPF; table and direct call agree | `kvm/image/run/controller.stdout.gz` |
| View mapping, original bytes and rollback | Pass | Same guest's selected/restored check files |
| Missing field and conflicting table objects | Rejected after load; Native behavior preserved | Same guest's negative-control files |

The first guest attempts reached the expected changed body, then failed the
negative-control assertions: duplicated ordinary root rows were invalid before
loading, while that control was intended to test table conflicts after loading.
The corrected input keeps the extra object table-only. The test also now expects
a function binding for this caller-holder case, rather than the table-only
case's empty function binding. Failed raw attempts are retained separately.

Limits: this honors explicitly recorded non-normal Native DWARF conventions;
it does not reconstruct arbitrary missing or specialized ABI facts from BTF.
Core-style discovery is a host control; the execution control is a module
public-caller holder. The kernel and loader are matched retained prepared inputs,
not a clean-current-HEAD kernel build. This does not solve deferred queue-origin
inheritance, mutable holder publication, retirement or full subsystem/container
acceptance. L9 remains open and L5 follows it. No coverage or performance
measurement is claimed.

Conclusion: the reader now treats the original compiler's private convention
as a holder obligation. A changed private body can use a formerly discarded
argument because its public caller is republished with it, with verified KVM
execution and rollback.
