# Address randomization through the native call boundary

The next BusyBox entry is `randomize_page`. WK's completed open-boundary
measurement `20261015T003254Z` admits its body and closure. BusyBox exec reaches
it, and its one native dependency, `get_random_u64`, has a scalar, zero-argument
BTF prototype. This makes it a small test of the runtime's first actual-entry
replacement containing a declared native call. The earlier RNG experiment
admitted private syscall executions but refused actual-entry loading.

`build_random.py` extracts the original configured Linux body from `mm/util.o`,
binds its RNG declaration through the project's native-set pass, and emits two
component objects. The second uses the ordinary O3 optimizer. The runtime loads
both, publishes one through its compiled C tracing-set manager, and alternates
them eight times while a real BusyBox exec call is held inside the old version.
The other nine groups retain their own bindings and epochs. Removal drains the
entry and closes both descriptors. No private execution substitutes for a failed
entry load.

The native-call registration accepts the component replacement context and
retains ordinary observer rejection. Stock prototype, pointer, reference,
sleepability and capability checks still apply. The RNG call is a direct
`.ksyms` call resolved at load. No symbol lookup occurs on that call path.

The separate native Linux guest observes the original entry and the return of
the original RNG. The compiled guest also observes RNG returns. The report joins
each source sample to exactly one RNG return from that task within the source
call, then checks the precise word-to-page relation. Independent guests need not
generate the same random words. Both guests execute the same BusyBox script.

The source sample clock begins after the diagnostic hold. These instrumented
sample durations do not establish zero ordinary-call overhead. Switch times
include the hold, quiescence, publication and request transport. The hold is test
instrumentation and does not implement quiescent-state detection.

Run a scoped native L1 relink with `build_native_boundary_image.py --build PATH
--out results/RUN`, then `run.py --busybox-random-link --kernel-build PATH/image-final
--source-group results/rt-busybox-vma-20261014-04/source.bc.gz --context-tool TOOL
--out results/RUN`. Run the preceding `--busybox-pending-effects` mode separately
on the same image, then use `extract_random_link.py --run results/RUN --regression
results/PRECEDING --contexts results/rt-random-filter-contexts-20261015-02 --out random-link-data`. The supplied context tool is the
retained source-component context linker, not a verifier or interpreter.

This extends code replacement on BusyBox paths. Source callback/timer/work
registration ledgers, owned-layout migration with all users republished, and
physical retirement remain separate obligations.
