# Independent rules on shared real Linux objects

Question: can separate cgroup rules remain active in namespace containers while
each selects its own compiled ext4, Unix socket and scheduler methods on the
same underlying Linux objects?

Setup: reuse the original Source image from the
[configured-holder control](../scoped-callers/analysis.md). Its automatically
derived readonly holders contain `ext4_llseek`, `ext4_dir_llseek`,
`unix_stream_sendmsg` and the fair-scheduler methods. The existing shared
component compiler and modified upstream LLVM BPF backend produced this image;
this experiment does not recompile or change those Source algorithms.

The existing autobind controller now has an independent-scope arm. While the
first image link remains active, its namespace workload starts the same image
loader with a separate peer cgroup. The peer gets newly loaded bodies and its
own rule. The controller compares actual selected method addresses across the
containers, checks the original file/inode/socket/table identities, and executes
the original seek, socket I/O and scheduler workloads. No second controller,
loader, binding pipeline or owner interface is added.

Closing the peer image restores the peer to Native behavior while the first
container continues through its original selected bodies. Closing the first
image then restores that scope too. Both containers create private mount, UTS
and network namespaces through the existing workload helper.

The current product image loader, rule helpers and autobind controller are
rebuilt with Ubuntu Clang 18.1.3 and the retained libbpf archive. The KVM guest
uses unchanged matched Linux 7.1.8 #61, built with Ubuntu Clang/LLD 18.1.3,
2 GiB memory, PCID/LA57 disabled, and `pti=off mitigations=off`. This retained
prepared kernel is not a clean-current-HEAD rebuild. The existing ext4 disk,
fixture module and prepared Source objects are reused.

| Focused control | Result | Raw evidence |
|---|---|---|
| Existing scope-conflict and enforced-selection unit | Pass | `results/autobind-l9/real-rule-scopes/unit.log` |
| Current controller and image loader builds | Pass | Same run's `controller-build.log` and `image-link-build.log` |
| Concurrent independent Source scopes in KVM | Pass; selected method addresses differ on shared real objects | `kvm/source_scopes/controller.stdout.gz`, `seek-selected.csv.gz`, `peer-selected.csv.gz` |
| Ext4 seek, Unix stream I/O and scheduler yield | Pass in both selected namespace containers | Same guest's selected check files |
| Peer detach while first rule remains active | Peer becomes Native; first selected body remains | `seek-selected.csv.gz` |
| Final detach and fixture release | Pass | `checks.csv.gz`, `rmmod.rc.gz` |
| Original Source-versus-Native workload | Pass with the current controller and loader | `regression/source_dispatch/` |

The ordinary verifier's memory-contract and native-sequence refusals remain in
both image receipts. The emitted versions run in the trusted eBPF tier. This
is execution evidence, not static admission. The loaded copies implement the
same original Source algorithms: distinct addresses establish independent
selection, not different application results.

Limits: the change extends the existing integration test; the independent-scope
mechanism was implemented in the preceding [scope work](../rule-scopes/analysis.md).
It adds no kernel instruction, padding, reserved entry or ordinary-call-path
instrumentation. This run does not resolve deferred-work origin, mutable holder
coherence, or complete retirement. In particular, the existing reused-work
counterexample still distinguishes constructor choice from enqueue choice.
No workqueue inheritance, whole-kernel instruction parity, performance,
coverage or full-suite result is claimed here. Complete L9 remains open.

Conclusion: enforced independent rules now have a real ext4/socket/scheduler
integration control with namespace containers, shared objects, independently
selected compiled bodies, independent detach and final rollback.
