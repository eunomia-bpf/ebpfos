# Public workqueue entries in independent kernel views

Question: can the generic function-entry mapping select original Linux work
construction in the same transaction as the real ext4, socket and scheduler
table bindings, under independent rules in namespace containers?

Setup: combine the retained automatically derived ext4/socket/scheduler entries
from the [real-path scope control](../real-rule-scopes/analysis.md) with the
existing compiled `work_on_cpu_key` holder. The shared image preparation module
builds one transaction from these existing compiler outputs. The work holder
contains the original `work_on_cpu_key`, its private `work_for_cpu_fn` callback
and its needed private helper. No Source body is rewritten for this control.
The modified upstream LLVM BPF backend produced the retained objects.

The existing Native diagnostic fixture now calls Linux's public `work_on_cpu`
API directly. That reaches the actual Core `work_on_cpu_key` entry, selected by
the generic stock-ftrace entry mapping. This arm has no fixture factory table,
owner adoption, new queue, enqueue hook or callback wrapper. Linux's original
constructor stores the selected private callback; the original worker invokes
it and the original completion path returns its result.

The same namespace-container and cgroup-rule control keeps independent image
links active. Real file/directory seek, Unix stream I/O, scheduler yield and
the public work operation execute in each scope. Selected table methods have
distinct loaded addresses across the containers. Existing Linux workqueue
trace events show `bpf_prog_…_work_for_cpu_fn` for selected operations and
`work_for_cpu_fn` for Native baseline, detached peer and final rollback.
Tracing is enabled equally for Native and Source controls. The repeated trace
code was moved into one shared test helper used by both work controllers.

The unchanged matched Linux 7.1.8 #61 guest uses Ubuntu Clang/LLD 18.1.3,
2 GiB KVM memory, PCID/LA57 disabled, and `pti=off mitigations=off`. This is a
retained prepared kernel, not a clean-current-HEAD build. The existing ext4 disk
is reused. The fixture is rebuilt in LINK's single build directory, using the
retained canonical v1.31 encoder. The first build used a stale encoder path
and failed before a usable module was staged; its raw log is retained. The
final module build retains its encoder warnings. No kernel implementation
changes or kernel rebuild are included.

| Focused control | Result | Raw evidence |
|---|---|---|
| Scope conflict/selection and image-manifest units | Pass | `results/autobind-l9/core-work-scopes/unit-final.log` |
| Fixture and current controller builds | Pass after correcting the encoder path | `module-final-build.log`, `controller-final-build.log` |
| Combined public entry and real table bindings in KVM | Pass under independent rules | `kvm-shared-trace/source_work_scopes/` |
| Selected original Linux worker callback | Compiled callback in both namespace scopes | Same guest's `work-*.trace.gz`, selected check files and image receipts |
| Peer detach while first scope remains selected | Peer callback becomes Native; first scope stays selected | `seek-selected.csv.gz` and work traces |
| Final rollback and fixture release | Pass | `checks.csv.gz`, `rmmod.rc.gz` |
| Older constructor/factory test after sharing trace code | Pass with Native peer and rollback | `older-work-kvm/linux_work_view/` |

The first combined run also passed before extracting the shared trace helper;
it is retained under `kvm/`. The final run above exercises the shared helper.
The ordinary verifier refusals remain in both image receipts. The emitted
Linux bodies execute as trusted eBPF, not as statically admitted versions or
Native substitutions. The workloads preserve the original algorithms and
results; callback identity supplies the execution evidence.

Limits: `work_on_cpu_key` constructs its work inside the selected operation and
waits for completion before returning. This control removes the earlier
factory requirement for that public Core path. It does not transport a choice
at enqueue time for reused or preinitialized work. The existing counterexample
therefore remains decisive. Mutable-holder coherence, complete callback graph
retirement and whole-image binding remain unfinished. No NOP padding, reserved
entry, new runtime instrumentation or call-path mechanism is added. This is
not a whole-kernel instruction-parity, coverage, performance or full-suite
measurement, and it does not mark L9 complete.

Conclusion: the existing generic entry and table mechanisms compose on real
ext4/socket/scheduler/workqueue paths in independently selected namespace
containers, with private original worker callbacks and independent rollback.
The missing enqueue-origin carrier remains the next L9 problem.
