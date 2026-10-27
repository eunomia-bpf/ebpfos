# Original timekeeping data and scheduler-class methods

This is an internal KVM diagnostic driven by
`python3 -B -m runtime.process.timekeeping_check --help`. It uses the public
`runtime.link.api.Session` library or `python3 tools/rt.py session` command.
There is no additional user interface.

The driver accepts two unchanged-source generations of `ktime_mono_to_any`
and `get_rr_interval_rt`, the matching SDK source/build/image, original binding
IR, native optimized IR/ELF, and the source-effects reader. It builds the observer
and client against that SDK. The time versions import the original `offsets`
array; the scheduler versions bind the original `rt_sched_class` method.
Scheduler-class objects remain shared.

On four CPUs, stock workers call each method and compare time conversions with
an independent stock timekeeping reader. The issuer uses SCHED_RR and checks
`sched_rr_get_interval`. Actual realtime/TAI changes and changes to the original
RR timeslice must reach both generations. Filtered kprobes count only these
explicit calls. The checks also record original allocations and class ordering,
reject a wrong owner and prototype before publication, restore each method,
close journals, remove probes, unload providers and call the restored originals.
A separate native boot checks the same relations without replacement providers.
Absolute clock values and addresses are retained, while cross-boot comparisons
use the stock relations rather than absolute realtime timestamps.

`control.h` is shared by the observer and client. Its private disarm command
avoids the stock FIOASYNC command; an earlier collision and the host observer
build failure are preserved in the [analysis and CSVs](../../experiments/rt-linking/timekeeping-bindings-20261027/analysis.md).
These are finite execution checks of native staged exceptions. No new Linux
source eBPF admission, performance result or general shared-state proof is claimed.
