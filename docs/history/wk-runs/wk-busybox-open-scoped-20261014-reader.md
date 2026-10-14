# Missing binding targets remain open

The scoped BusyBox controller stopped in the unit inventory reader after native marking: `__hrtimer_run_queues`, `do_task_dead` and `__smp_call_single_queue` hit LLVM's null `ValueAsMetadata` assertion. The first failure is now recorded promptly and queued work is cancelled; the earlier thread-pool cleanup waited for submitted tasks before exposing the exception. No caller KVM verdict had been produced.

The [reader control extract](wk-busybox-open-scoped-20261014-reader.csv) reproduces the old reader's SIGABRT with a binding whose retained complete bit accompanies a null target operand. A function erased after binding discovery can invalidate that operand. Ignoring it while retaining the complete bit would falsely close the target set.

The generic binding reader now validates every target before trusting completeness, retains all known function targets and leaves missing or malformed targets open. Unit inventory propagates incomplete function-binding obligations to the caller's open-edge flag. Twelve native-inventory controls and eight existing extraction controls pass; the old native reader fails the new control. Valid native-call marking and known partial-set dependencies remain intact. These are host controls, not new Linux admission or execution.

Re-extracting and native-marking those three original roots reproduces SIGABRT in the frozen old reader for each. The repaired reader returns zero for all three, retains their original root bodies and records respectively 3/1/2 open binding obligations and 4/3/1 native callees. The actual native-marked inputs and both reader logs are compressed beside `reader-real-replay.json.gz`; no root is promoted to closure-complete by discarding a lost target.

The scoped controller consumes the repaired reader only for dependency inventories, with its actual executable hash recorded separately. The original extraction and eBPF lowering tools remain pinned at `bd50987d7b37`; P's image, original inline IR, registered definitions and guest limits are unchanged. The active whole-image batch keeps its already built tools and boundary; this generic compiler fix is available at its next completed boundary.

Raw: `results/wk-busybox-open-scope-20261014/reader-before-failures.zip`, `compile-group-failure.json.gz`, `reader-control-before.gz`, `reader-control-after-*.gz`, `reader-control-build.gz`, `reader-repair.json.gz` and compressed reader sources. Final scoped compile/admission/closure counts remain pending.
