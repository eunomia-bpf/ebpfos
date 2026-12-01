# Call-shape and noisy timings did not establish product speed

November 16's [host scheduling controls](../../experiments/perf/realtime/analysis.md)
show two further attribution traps. All four QEMU vCPU threads can share the
same name, and tracefs can use global host TIDs while QMP reports namespace
TIDs. The qualified observer joins launch ancestry with boot KVM vCPU IDs;
the failed name-based control remains unresolved. A full guest event run also
overran despite a successful workload. Missing events can associate an old
timer or wakeup with a later cycle, so lossy correlations remain explicit
candidates rather than established durations. Event-output filters do not filter
stacktrace triggers: install the same condition on the trigger, or every
filtered-out wakeup still records an unrelated stack. Retain the installed
filters and triggers with the raw capture. Parallel per-CPU compression
needs nonblocking drains: disabling tracing wakes global pipe waiters without
necessarily waking a blocked per-CPU reader. The failed guest and subsequent
successful short pilot are retained. Serial receipt markers still do not
establish a precise guest/host clock bridge. An optional synchronous UART
observation instead brackets actual KVM I/O with guest monotonic samples.
One message can finish on another vCPU: merge the launch family's bytes by
time, rather than matching per TID or including another guest's serial data.
After breaktrace, trace-marker annotations can fail while the independent
clock samples and UART drain succeed; retain both statuses separately. Each
result bounds only the local epoch difference at its first byte. Start/end
observations do not establish constant offset, clock drift or causal latency
subtraction across the workload.
Keep pre-window scheduling state and clip crossing episodes separately; an
empty initial interval list is not proof that every vCPU was running.
Scheduler wait also omits host time handling VM exits while the thread runs.
Record exit/entry phases, preserving reasons such as guest-requested idle,
and intersect them with scheduling intervals rather than adding overlaps.
The richer event stream overran one host gzip pipe in a real short control;
parallel per-CPU compression and larger buffers qualify only the subsequent
short controls. Loss flags remain explicit in host and guest reductions.

The [sixteen-caller CRC reuse](../experiments/eval/git-crc-sixteen-reuse-20261022/analysis.md) keeps both candidates yet realizes +29.72s/−10.77s bounded net: 25.99–27.00s rollout overhead was absent from the decision fee, while both full audit/history balances stay negative. The [next fixed-workload trial](../experiments/eval/git-crc-rollout-budget-20261022/analysis.md) charges a predeclared27.000s prior-rollout allowance and changes one qualification-only keep into a rejection; both new futures remain unobserved,with no avoided-loss credit. The [source-pack mode comparison](../experiments/eval/git-crc-source-deployment-20261022/analysis.md) measures a15.172ms whole-run remainder outside recorded phases;charge that remainder in full to each standalone agent comparison rather than call phase sums contiguous wall time. Shared preparation is charged once per standalone mode;the modes and overlapping histories are not additive. Normalize with receipt commands:the uniform complete-mode receipts record4,290 public CRC calls and4,258 actual compiled component requests per Git job. Public calls include NULL-input initialization calls that issue no component request. An assumed4,097 from input size failed a readback diagnostic;counting public calls as requests also mislabeled the source-pack total. Timings and selection decisions are unchanged by the corrected counts. Fixed fixture restrictions also stopped the [one-MiB selector](../experiments/eval/openssl-small-live-20261022/setup-refusal/analysis.md) at its retained64MiB check and the [longer-reuse controller](../experiments/eval/openssl-small-reuse-20261022/setup-refusal/analysis.md) at its512-batch check. Their corrected constants accompany the new fixture and horizon; original compiled bodies and decision arithmetic remain unchanged. All three failed guest attempts stay recorded and charged; neither is a compiler/verifier rejection.

The [October21 witnessed clock curves](../experiments/eval/witnessed-clock-scale-20261021/analysis.md) retain identical controller/native/BPF objects across eligible HPET and TSC clocks. Four KVM guests check196608 timed requests/4096 boundaries and retain24 actual source-call readbacks. Zero-call native requests cost18.96–19.84us on HPET versus29.69–30.00ns on TSC. TSC one-call test-API/native request ratios6.65–9.10x price fixture entry; paired large-window source prices still include preparation,loop,hash and API variance. The CSV records actual clock selection and each clock class. An available wall clock does not imply a POSIX CPU clock: runtime358 returns EINVAL for CLOCK_PROCESS_CPUTIME_ID before admission; the [CPU-counter refusal](../experiments/eval/witnessed-cpu-scale-20261022/clock-refusal/analysis.md) retains that failure. The [full22-function cohort](../experiments/eval/witnessed-tsc-cohort-20261021/analysis.md) also retains a guest clock refusal before any admission; one clock-only reboot reuses its binaries, and the CSV keeps the refusal and corrected incomplete-report wording. The [concurrent rerun](../experiments/eval/witnessed-concurrent-20261021/analysis.md) retains two more TSC refusals before admission, then measures HPET batch throughput with parent-only timestamps; those batch costs remain separate from TSC per-call estimates. The [four-step CRC qualification](../experiments/eval/git-crc-four-steps-20261021/analysis.md) stops cost-rejected proposals before future jobs: qualification gains receive no future savings credit. The [pointer/countdown CRC](../experiments/eval/git-crc-pointer-loop-20261021/analysis.md) reduces180→170 BPF slots yet runs0.21–1.42% slower in Git qualification; both episodes reject it and run zero future jobs. Slot reductions require a separate application measurement. The [inode fixture](../experiments/eval/witnessed-inode-flags-20261021/analysis.md) first rejected a standard ABI forwarder; corrected fixture validation follows its existing recognizer, and captured stock-JIT calls reach the225-byte original implementation through the wrapper before a source price is reported. The [two-stream CRC](../experiments/eval/git-crc-parallel-blocks-20261021/analysis.md) has a30-slot public export but410 more outlined slots; count generated bodies before comparing code size (440 versus180 total CRC slots). Its 5.85–8.08% Git slowdown is measured separately. The [VMA curves](../experiments/eval/witnessed-anon-scale-20261021/analysis.md) repair partial-copy readback: audit successful guests before archiving when a later clock refuses, preserving the incomplete state; saved-VM replay retains three transfers with zero new KVM calls. The [fresh delta-pack evaluation](../experiments/eval/git-crc-fresh-delta-20261021/analysis.md) first stops before KVM because Git verify-pack requires matching input.pack/input.idx basenames; rename the index to expected.idx after verification. Its delta-entry size is delta instruction bytes, not reconstructed object bytes: sum actual object sizes for the application payload, retain packed/delta sizes separately, and preserve the zero-KVM preparation stop and charged retry cost. The [mixed reuse episode](../experiments/eval/git-crc-mixed-reuse-20261021/analysis.md) restores support.h into the detached controller include directory; its initial missing-header stop has zero KVM attempts and is charged to the retry. For a four-slot workload mixture, fixed every16th-job audits would alias one pack type: rotate the pack schedule each16 jobs so comparison arms and native audits retain the declared50/25/25 proportions. The [mixed caller-scale study](../experiments/eval/git-crc-mixed-scale-20261021/analysis.md) checks canonical CONFIG_NR_CPUS=8 even when the host exposes16 cores. Run8 callers on8 guest CPUs and16 callers as explicit oversubscription; rotate all16 private caller positions equally and keep the earlier four-vCPU cohort separate. The [eight-caller qualification](../experiments/eval/git-crc-eight-reuse-20261021/analysis.md) feeds aggregate batch_ns/8 into the unchanged per-job selector and keeps8,192 future jobs as1,024 eight-job batches. Preserve those units in decisions and reports;batch throughput cost is separate from individual job latency and isolated source-call cost.

The [October20 streaming comparison](../experiments/eval/openssl-stream-20261020/analysis.md) catches an omitted cost: the preceding OpenSSL controller charged the prefix before its compiled guest but excluded that guest’s validation and publication trials. Charge the current compiled evaluation before making the decision, keep historical prefix receipts explicitly lower bounds, and balance original/unchanged/proposal order. The corrected cost scope changes no earlier refusal or timing.

The [October20 hook-free hashing run](../experiments/eval/hook-free-hash-20261020/analysis.md)
reverses the initializer-only request gain when the workload also executes
Linux's compressor. The first two timing boots expose TSC refinement and
inter-vCPU skew; HPET-selected repeats keep clock brackets in the prices.
Do not extend initializer prices to complete hashing or force unstable TSC
for finer timestamps. Earlier attempts remain charged and compressed.

The [October19 Git policy study](../experiments/eval/git-mmap-agent-20261019/analysis.md)
retains a successful native-only sham whose logical phase is named proposal
butwhose actual linked flag is0. The first PTE readback incorrectly expects
16 resident pages fromthat label;the corrected reader uses installed state
andretains0 fornative shams/siblings. The saved guest isnot repeated andits
proposal-named timing isnot compiled-policy performance. [Reader refusals](../experiments/eval/git-mmap-agent-20261019/setup-refusals.csv)
and[ordinary/PTE data](../experiments/eval/git-mmap-agent-20261019/ordinary.csv)
preserve the difference. Host work afterprimary inputs were frozen remains
excluded/unamortized fromthe fixed decision fee andreported inwhole study wall.

The [October19 packaged SQLite study](../experiments/eval/sqlite-cli-agent-20261019/analysis.md)
repeats the unit problem in a syscall-loop extract. Its128 iterations each
perform mmap,read andmunmap:128 mapping cycles are256 syscalls. The first
functional CSV mislabeled23,040 cycles as syscalls;the corrected count is
46,080 syscalls perboot. Raw outputs andtiming ratios are unchanged,andprices
are explicitly ns per complete mapping cycle,not isolated mmap orbinding
latency. [Unit correction](../experiments/eval/sqlite-cli-agent-20261019/count-units.csv)
retains the old label/count and0 additional KVM/compiler calls.
The same study's preparation-era contract still called indexed work a native
sibling after the task route closed. The frozen primary plan always ran that
work as a separate serial global control. Its [scope correction](../experiments/eval/sqlite-cli-agent-20261019/scope-correction.csv)
preserves the old task contract andupdates only the current metadata;no
execution plan,timing orselection changes. Regenerate descriptive contracts
from the actual frozen plan when a route changes,as well as input hashes.

The [October19 accounting agent round/CSVs](../../experiments/eval/agent-evolution-memory-20261018/accounting/analysis.md)
confirms that its proposed namespace shortcut folds away: CONFIG_USER_NS is
absent from the actual autoconf header, and the emitted conversion helper takes
only a numeric GID. Pair copying was already RT's algorithm. Check configured
output before attributing an effect to a source-level guard. The matched
ordinary getgroups loop is0.979812× native, yet complete BusyBox job gain
is−19.260%, only7/48 wins, and native-only application shams are noisy too.
The agent rejects it and actually runs5,000 future jobs natively. Do not turn
a small syscall-loop improvement into an application gain or a causal
regression proof. An initial four-guest RAW/MONOTONIC mixture correctly fails
the shared reader; all four final arms use MONOTONIC, including kernel brackets.
Keep the initial diagnostics, unsubtracted clock controls, API wall, ordinary
syscall interval and application time distinct; selection brackets are not a
global switching pause. All40 actual kernel brackets fit their matching API
intervals. The21m51s launch-to-final-receipt filesystem wall proxy includes
agent/orchestration gaps and cannot be replaced by294.939s of charged
preparation/qualification or called an instrumented complete agent-round timer. Raw: `results/wk-agent-accounting-20261019T001555Z/`.

The [October18 three-file cost study/CSVs](../../experiments/eval/named-file-costs/analysis.md)
first records exactly532,720 compiled calls but omits the emitter’ssite metadata
from its catalog. Logical selection andpositive counters do not manufacture
entry-byte readbacks:the common reader refuses the empty table. Keep those
four guests as a distinct metadata-incomplete attempt,restore the actual site
metadata,andrepeat the fixed native/counted/priced/native protocol. The complete
second attempt gives1.009–1.052× syscall-window costs and1.033× BusyBox dd,
with native sham drift still visible. These are not binding-only prices or
usefulness gains. Raw `results/wk-named-file-costs-20261018T140548Z/` retains
both attempts andthe initial reader refusal.

A direct call in source, a small timestamp difference or more observed calls does not establish near-native performance for the compiled kernel.

The [October18 peer-disruption measurement/CSVs](../experiments/eval/dup3-switch-disruption/analysis.md)
records120–124ms median restoration API walls while three workers continue
checked fstat work. The largest joint no-sample interval inside a request
is1.225ms;native and unchanged-request controls retain their own large tails.
A228.973ms single-peer sample interval spans a3.614ms request,so neither its
full length nor one stalled CPU can be labeled a global switch pause.
Intersect timestamped intervals from all peers and clip to the request;
never merge adjacent intervals across an observed progress sample. Four
reader controls cover these distinctions. Host invocation walls also include
large serial exports:the reverse controller takes12.405s while the complete
host guest invocation takes207.315s. Keep guest work,transport,API walls and
isolated kernel-pause claims separate. Raw:
`results/wk-dup3-switch-disruption-20261018T040757Z/`.

The [EV memory-policy resource follow-up/CSVs](../../experiments/eval/usefulness/resource-analysis.md)
retains the earlier 63–64% protection-loop gain but finds a functional cost:
under equal 512-VMA headroom the verified replacement completes 256 protection
pairs then returns ENOMEM, while native and unchanged compiled code complete
512. Two independent KVM pairs reproduce it. At 4,096 regions it doubles VMA
count, adds at least 1.5 MiB of VMA struct payload and raises unmap cost roughly
1.7–2.1x. The narrower loop result remains valid; it cannot establish a general
policy improvement. The first unavailable sysfs-size measurement stays blank;
actual guest BTF supplies the later payload estimate, excluding allocator and
other metadata costs. Static memory-safety admission does not establish
application success or account for omitted lifecycle work. Raw evidence is
`results/ev-eval-20261016-06/`; no product verifier or budget changes.

The [protected-record follow-up](../../experiments/eval/usefulness/records-analysis.md)
counts the whole five-page arena including both guard regions, unlike the
earlier three-page-only mapping counter. Its first reader incorrectly requires
one initial VMA and stops on valid data from a successful guest. Preserve that
reader/stop receipt, accept the actual positive counts and rerun only extraction:
original3→3, revised3→5, both zero after unmap. Different address-range counters
cannot be compared as a new leak or recovery. Full allocation-lifetime costs
still include setup, validation, snapshots and teardown; the two extra VMAs
remain a resource cost even when they improve update throughput. Raw:
`results/ev-eval-20261016-14/`.

The [live record continuation](../../experiments/eval/usefulness/live-record-analysis.md)
holds a transaction open with its middle page writable while code is restored.
Both native and compiled controls have five arena VMAs at this point because
permissions differ. Closing the transaction restores matching data-page
permissions and native merges leave three VMAs including guards. Compare
protection state as well as address range before calling a VMA count a rollback
failure or policy leak. This case is bounded data continuity, not a general
inverse for memory state; the earlier late-limit ENOMEM counterexample stays.
The warm-start also makes the first stream request1→1: retain36 loaded
requests but only33 version changes. An unchanged request must not supply
the reported minimum of a version change.
Raw: `results/ev-eval-20261016-15/`.

The [native-policy oracle/CSVs](../../experiments/eval/overhead/native-oracle-analysis.md)
uses two new native Linux images from the same original/revised C frontend
outputs as the verified memory replacement. Its original native predicate is
151bytes/52 instructions, while the older retained image has150/51. Even the
unchanged source does not establish identical native machine code after a
new LTO link. The new native pair measures the policy's native benefit; two
extra native guests of the retained image provide the separate same-image
baseline for the272-entry cohort. Cross-image revised/native ratios still
include271 other compiled entries, allocation history and run chronology;
they cannot be labelled isolated compiler overhead. The shared host remains
uncontrolled and the visible BusyBox/accounting/scheduling spreads are retained.
Native boot-time policy tests also do not add live-transaction continuity or
undo the earlier fragmentation/ENOMEM counterexample. Raw:
`results/ev-eval-20261016-17/`.

The [current complete-source per-call comparison](../../experiments/eval/overhead/current-state-analysis.md)
repeats state-matched native/verified calls with the actual EV16 bodies and
separate ordinary/observed guests. Shared-state median differences remain
+10/0 ns, while observed memory commands take 1.34–1.62x the ordinary copies.
Input reads before timestamps warm the predicate's fields; tracing remains in
the span, and the task-switch exclusions omit interrupted-call latency. Equal
medians at this resolution cannot prove zero production cost. Whole-command
observer differences include independent-guest variation and cannot be
subtracted from individual spans. This one-entry result also cannot replace
the earlier 272-entry cohort's workload ratios. Raw:
`results/ev-eval-20261016-18/`.

The [post-refusal record continuation](../../experiments/eval/safety/refusal-analysis.md)
adds application work before healthy republication. Earlier retained-process
refusal tests immediately selected healthy code, so later successful work did
not isolate the still-active version after rejection. The new counted guest
records 32,768 calls to the active predicate and zero to its inactive copy in
each post-refusal batch; timestamped requests exclude intervening publication.
Entry-byte agreement and outcomes alone do not establish that execution path.
These six active refusals plus three cold refusals remain distinct, and the
bounded result establishes neither execution of faulty code nor a state
inverse. The initial analysis writer also stops on textual True membership
flags where it expects integers; reading the actual CSV schema fixes only the
analysis, with its initial source/error retained and no guest rerun. The [October19 interpreter reader](../../experiments/eval/accounting-python-agent-20261019/reader-control.csv) likewise rejects emitted double text 9.25186e+09 through an integer-only parser, then a shadowed local attempts list contains paths instead of execution rows. Read the emitted numeric schema and keep file paths separate from measurement rows; completed guests are re-read, not rerun. Its first packed replay then differs only in load-receipt row order: normalized directory2/7 versus tar7/2. Sort receipt paths for deterministic extraction, retaining all rows; raw ordering andthe failed equality remain in[replay control](../../experiments/eval/accounting-python-agent-20261019/replay-control.csv). Original text and common-controller decisions remain unchanged. Earlier fragmentation/ENOMEM after code rollback stays. Raw:
`results/ev-eval-20261016-19/`.

The [SQLite control](../../experiments/eval/usefulness/sqlite-analysis.md)
first refuses default/WAL setup in native Linux: the retained image disables
FILE_LOCKING, and its fcntl_setlk stub returns EACCES. Preserve that native
application/configuration failure; it supplies no compiler rejection. The
successful private-connection control explicitly uses SQLite's built-in
unix-none VFS and DELETE journal, and does not establish normal concurrent
SQLite support. Guest statfs identifies tmpfs, correcting the host recipe's
ramfs wording. Worker-only counters also change the observation window from
prior background-inclusive counts. Neither a favorable timing ratio nor the
earlier protection-loop gain establishes a general application benefit.
The reused IPC fields are decoded as SQL row updates/connection identity,
with snapshots zero: give this experiment no COW or physical durability
credit. Raw: `results/ev-eval-20261016-20/`.

The [guarded-memory library control](../../experiments/eval/usefulness/sodium-analysis.md)
repeats this coverage lesson with a real mprotect API: default libsodium
allocations retain4 KiB locked, receive0 selected-predicate batch calls and
show no policy gain. An explicit sodium_munlock-before-initialization control
receives calls and lowers batch cost by61.2–62.5%, while removing locking.
Retain both configurations; API similarity does not establish the selected
code ran, and an unlocked control cannot claim faster default guarded
allocations. Permission-fault/COW checks and code restoration do not establish
general security equivalence or undo earlier memory-state effects. Raw:
`results/ev-eval-20261016-22/`.

The [concurrent guarded-memory follow-up](../../experiments/eval/coverage/concurrency-analysis.md)
finds zero selected-entry calls in unlocked fork workers even though the earlier
single-process client used that entry. Allocation and fork history changed;
API names and COW checks do not establish the same path. Unlocked threads do
reach both bodies, but post-call observations have multiple mm users and true
returns, outside the single-user policy guard. Even one worker thread shares
its mm with waiting main. Keep these zero-hit/guard-inactive controls and all
costs; do not generalize the earlier gain or infer all-worker-CPU coverage from
four pinned workers. Raw: `results/ev-eval-20261016-30/`; adjacent case/decision
CSVs retain the observations.

The crypto follow-up repeats the initialization-order trap: sodium_munlock
clears the protected allocation, so initializing a key before it corrupts the
client's own expected state. Preserve the failed native guest (three controller
errors), check zeroing before initializing key/nonce/counter, then retain both
corrected controls. This client failure supplies no kernel/verifier failure
and those controls establish no crypto policy benefit. Raw:
`results/ev-eval-20261017-42/diagnostic-unlock-order/`; completed-control snapshot
`results/ev-eval-20261017-42/ev-handoff/`.

## What happened

The [completed `175901Z` WK named delta/CSV](../history/wk-runs/wk-20261011T175901Z-completed-name-delta.md)
retains an observer that expected `completed-clock.json.gz` immediately after
full publication. That compact retention file was absent, while the actual
`cache-metrics.json.gz` already held a completed 10,912.735860-second snapshot.
The failed host recipe/output remain as `verify-control.py.before-clock-fix.gz`
and `verify-clock-initial.log.gz` in the named-delta raw child. Reading that
actual completed snapshot and retaining a small phase-labelled clock extract
fixes the observer without inventing a timing or rerunning compilation/KVM.
Its 181.88-minute scope includes first reporting/publication and payload
retention, before cache pruning; the 176.09-minute pre-report clock is a
different interval, and neither measures source execution or an isolated pass.

[5eb00ad5](https://github.com/eunomia-bpf/ebpfos/commit/5eb00ad5), 2026-07-27, records that `tsc=reliable` did not select TSC over kvm-clock; the failed clocksource preflight supplied no measurements. The [execution study](../history/before-end-state/execution-model.md) explicitly studies call shape rather than latency. October [runtime history](../history/runtime-before-end-state/README.md) retains overlapping timing ranges without claiming speedups. [Native cohort rounds](../history/runtime-before-end-state/NATIVE-COHORT.md) report scheduling/window differences rather than causal execution gains. Current [PX2 tail-call lesson](px2-native-tailcall-comparison.md) records different native/BPF call optimization.

The 2026-10-10 [cold-error outlining control](../../experiments/proto/archive/native-abi/cold-error-outlining/analysis.md)
retained a paired all-error penalty of 4.396 cycles per input in its initial
512-input KVM guest and 27.845 cycles in a 4,096-input guest. Both matched
all outputs; hot/rare timing spreads included zero. Batch size, actual JIT
and private-stack addresses, and measurement windows changed together. The
penalty cannot be assigned solely to the extra call or extrapolated as a
universal call cost. Raw: `results/proto-cold-error-outlining-20261010/` and
`results/proto-cold-error-outlining-long-20261010/`. Stack movement and unchanged
verifier states remain separately observed facts.

The 2026-10-03 [70f9e6ab](https://github.com/eunomia-bpf/ebpfos/commit/70f9e6ab) control rejected an actual mixed-clock comparison. On matched inputs, concurrent per-call timing improved 14.9%, single-CPU timing moved +0.1%, and BusyBox elapsed time moved +7.3%; the commit explicitly claimed no BusyBox speedup. On 2026-10-06, [runtime timing notes](../history/runtime-before-end-state/README.md) retained negative HPET slope estimates and watchdog timeouts even after increasing to 64 sub-batches. Stage costs were non-additive and the historical 13–14 ns body was a different fixture. Raw: `results/s-composed-perf-20261003/canonical-twelve-diagnostics-*/` and the dated HPET sample record linked from that archive. Matching output validates the tested behavior, not the causal attribution of noisy timing or end-state performance.

Older setup-window, FUSE baseline, cache-policy and lifecycle comparisons belong to the [historical evaluation summary](historical-evaluation-harnesses.md). Their [published detailed review](https://github.com/eunomia-bpf/ebpfos/blob/4505a83a/docs/lessons/performance-attribution.md) retains the negative and mixed comparisons and the unmeasured causal claims. Those external ratios supplied no current compiler speed evidence; the kernel clocksource and compiled-body controls above remain separate.

On October 4 [992db379](https://github.com/eunomia-bpf/ebpfos/commit/992db379) retained unstable clock-pair costs from earlier non-paravirtualized guests; their diagnostic clocksource was `tsc`, and the paravirtualized guest reported inter-CPU TSC skew. Its [whole source-call record](https://github.com/eunomia-bpf/ebpfos/blob/992db379/experiments/lk-component-linker/STATUS.md#measured-source-call-placement) then compared the original `is_mergeable_anon_vma` calls in two VMA callers on the same feature-config `kvm-clock` image, recording that clock before/after each phase. Instrumentation bracketed the source calls and a consecutive-clock control, preserving the helper body and negative/outlier samples. Corrected copy medians were 50/50 ns versus 1,170/960 ns through the historical L1 path. These estimates included helper work, argument/register setup and timer perturbation. After removing the unused helper export entry, [1fa79546](https://github.com/eunomia-bpf/ebpfos/blob/1fa79546/experiments/lk-component-linker/STATUS.md#entries-separated-from-internal-members) reported copy medians of 60/50 ns and two helper copies totaling 1,243 bytes versus one dynamic copy of 626 bytes. That corrected run retained one negative sample and all outliers. Raw: `results/lk-call-cost-20261004/{copy-kvm-clock,dynamic-kvm-clock}/` and `results/lk-entries-20261004/copy-kvm-clock/`.

The recovered October 5 LK scalar integration uses HPET in its completed reload window: native/owned/borrowed medians are 18.4375/34.658203125/34.4921875 ns per call. Earlier TSC attempts stopped at BTF, info-query or one-shot epoch failures. The separate resumable experiments reruns the scalar fixture with TSC, retaining medians 2.7734375/18.7509765625/18.4775390625 ns; its resumable compiler controls remained host-only. Both records include source/helper work and clock/loop amortization, so subtracting medians across clocks/runs supplies neither a speedup nor isolated call overhead. Both completed windows identify unchanged S Linux 7.1.8 #43, Clang/LLD 18.1.3, four CPUs, two active/six cumulative program loads and three fixture source members; the resumable report’s earlier #41 label for the completed scalar run was wrong. The actual earlier BTF/info-query failures used #41 (`kvm`) and #42 (`kvm-fixed`), while the later publication, fresh-seal and completed reload stages used #43; the guest CSV preserves those distinct builds. [Scalar scope and samples](../history/data/lk-cpp-slots-20261005.tar.gz.measured-scope.csv), [resumable archive’s separate scalar scope](../history/data/lk-cpp-resumable-20261005.tar.gz.measured-scope.csv), [actual scalar guest identity](../history/data/lk-cpp-slots-20261005.tar.gz.guest-scope.csv), [actual rerun identity](../history/data/lk-cpp-resumable-20261005.tar.gz.guest-scope.csv).

## Root cause

The October 10 [be35ac51 warmup control](https://github.com/eunomia-bpf/ebpfos/commit/be35ac516a87dd4088abd07da1ceb0dd658f445c)
times identical shuffled records after replayed versus four different warmups.
At zero work, fresh-minus-replayed BPF costs are +34.027/+35.609 cycles/record,
despite no group helper calls. At 112 steps, the paired change in sharing
penalty is −20.297 cycles/record (middle half −24.664 to −12.699), with the
same loaded text. All 4,848 aggregate batches match. The distinct
[warmup-history lesson](px2-shuffled-caller-warmup.md) keeps the earlier-variant,
unobserved clocksource and uncontrolled host limits; no predictor/cache cause,
universal call price or Linux-function speed follows. [Analysis and paired CSVs](../../experiments/proto/archive/loops/loop-shuffled-callers/analysis.md).

The 2026-10-10 [acb59780](https://github.com/eunomia-bpf/ebpfos/commit/acb59780)
[eight-caller sharing control](px2-eight-caller-sharing-cycles.md) reduces JIT
text 3,778→2,741 bytes while mixed BPF shared-minus-inline timing is +4.430
cycles/input, middle half −2.953 to +7.652. The [59ba9799](https://github.com/eunomia-bpf/ebpfos/commit/59ba9799)
[caller-order control](px2-caller-order-sharing.md) keeps the same loaded code
and per-caller records; its zero-count inline order penalty is +4.926
cycles/record despite zero group calls. All eight within-trial order effects
on sharing have middle halves containing zero. These are 1,616 and 3,232
checked aggregate batches respectively, not a Linux-function speed result.
Raw: `results/proto-loop-eight-step-sharing-cycles-20261010/` and
`results/proto-loop-caller-order-20261010/`, with adjacent full samples/pairs.

Common baselines cancel in same-kind paired differences, but separate timed
windows remain noisy; all negative adjusted samples and outliers are retained.
Order effects on sharing are four-window within-trial contrasts, not a
difference of marginal medians. Inspecting code shape, complete records and
these distributions costs measurement effort and supports honest placement
choices under [design Performance/P4/P6](../../docs/design.md). It changes no Linux
effects or stock limits, isolates no CPU mechanism and selects no universal
inline/shared policy. The workload permutation supplies no permission to
reorder Linux's volatile events.

The 2026-10-06 [92ba0f9f longer-sample record](https://github.com/eunomia-bpf/ebpfos/blob/92ba0f9f/experiments/s-composed-perf/README.md#retain-longer-hpet-samples-and-their-raw-durations-2026-10-06) measured unchanged kernel, compiler entry and providers with 64 rather than eight checked sub-batches. The packed-bridge median changed 131.724→58.431 ns and pointer 63.375→55.620 ns; these were sampling changes, not code speedups. Per-ioctl CPU pinning stayed at 2,048/4,096 calls. All 31 post-warmup pairs, negative slopes, raw durations and watchdog timeouts remained; raw sums and derived invocation counts were checked. Three four-vCPU KVM guests completed. Evidence: `results/s-long-batches-20261006.tar.gz`; seven host format/consistency tests also reproduced old-format medians. Longer aggregate sampling narrowed ranges but left substantial noise. It cost measurement time rather than changing source fidelity or stock admission, and cannot turn nonadditive stage loops into a full-call cost decomposition.

Inference: timer identity, ABI glue, compiler optimization and host scheduling can dominate the effect attributed to a lowering.

The [timing record](https://github.com/eunomia-bpf/ebpfos/blob/992db379/experiments/lk-component-linker/STATUS.md#measured-source-call-placement) establishes unstable early clock controls and reported skew, but does not isolate their entire physical cause. Inference: subtracting a noisy clock-pair estimate can dominate a short helper measurement. The instrumented interval also includes source-body/setup work, so it cannot be relabelled as the cost of a call instruction.

## Options and trade-offs

Microbenchmarks are cheap and isolate one mechanism, but can omit entry cost or compare different work. Same-source, same-machine end-to-end tests plus disassembly and actual timer configuration cost more effort and support P6. Reporting bounded distributions and confounders is honest; no new timer/provenance gate is required without a concrete measurement need. Stock admission and semantic fidelity remain separate prerequisites.

Retaining all samples and pairing clock controls exposes noise; discarding negative corrections or outliers would conceal it. The [same-image kvm-clock comparison](https://github.com/eunomia-bpf/ebpfos/blob/992db379/experiments/lk-component-linker/STATUS.md#measured-source-call-placement) cost a feature-config build and 800 exact BusyBox commands per placement, with 4,000 samples. It preserved source calls and stock verification, but excluded twenty cached providers and used an image different from the canonical cohort. Copying was selected only for this measured helper, trading an extra source-body copy for lower observed call-plus-body latency. S's 13.4–14.1/141–149 ns values used different bodies/images/paths; single verification-time observations were also noisy. Today's [bound direct compiled calls](../../docs/design.md) require their own same-source measurements rather than inheriting costs from retired native L1 glue.

For these scalar windows, retaining clock/stage labels and source-member counts takes reporting effort but preserves the actual measured work. Same-clock, same-source paired calls would be needed to compare a placement; resumable guest execution would separately be needed to time continuation cost. Relabelling scalar slot samples as resumable costs or comparing incomplete TSC epochs with the completed HPET path avoids that effort while answering a different question. Neither option changes source fidelity or stock admission, and no current kernel performance conclusion follows from the retired native carrier. [Scalar integration limits](../history/data/lk-cpp-slots-20261005.tar.gz.md), [resumable integration limits](../history/data/lk-cpp-resumable-20261005.tar.gz.md), [current design Performance](../../docs/design.md).

## Decision and rule location

[Design Performance](../../docs/design.md) compares against the same Linux source; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest real evidence.

The [placement report](https://github.com/eunomia-bpf/ebpfos/blob/1fa79546/experiments/lk-component-linker/STATUS.md#entries-separated-from-internal-members) chose copies for the measured member and retained the unqualified raw samples; no choice for unmeasured members or full-cohort speedup was inferred. [Design Performance](../../docs/design.md) owns the current same-Linux comparison, and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest evidence scope.

## Notice it early

Inspect native and BPF disassembly, clocksource, caller glue, work per sample and timing spread before assigning a causal gain.

Compare consecutive-clock controls with the measured interval and record the actual guest clocksource. Inspect negative corrections, outliers, helper work, setup and instrumentation before assigning a placement cost. Keep sampled commands separate from primary source-execution counts. [Source-call method and limits](https://github.com/eunomia-bpf/ebpfos/blob/992db379/experiments/lk-component-linker/STATUS.md#measured-source-call-placement).

## Related lessons

[measurement identity drift](measurement-identity-drift.md), [workload oracle boundaries](workload-oracle-boundaries.md), [px2 native tailcall comparison](px2-native-tailcall-comparison.md).

## Recovery operations versus unique loads, 2026-10-12

The [WK resumed-report control/CSV](../history/wk-runs/wk-20261012T032234Z-report-reach-control.md) compares actual cumulative recovery metrics with the completed raw audit: 29,694 executed and 11,556 reused load operations represent 18,331 unique complete records, twelve cached. These counters describe cache load lookup misses/hits: recovery can repeat lookups, but individual guest retries reuse the already selected inputs without incrementing them. The [later named context delta/audit CSV](../history/wk-runs/wk-20261012T115821Z-completed-name-delta.md) verifies 18,804 distinct complete loads (13 cached), including nine initially partial records completed by individual retries; its 18,791 misses do not count those retries as additional misses. Label lookup counters separately from audited distinct records and guest attempts. The pre-report clock accumulates active attempt windows and is not an uninterrupted incremental latency measurement. The report's default rerun example also cannot establish the running controller's four-worker schedule. This is reporting scope, with unchanged raw metrics, guest configuration and verifier limits.

## One source loop became several machine-code loops, October 12

[RT's ordinary-call comparison](../archive/experiments/rt-component-runtime/switch-analysis.md)
passes functional comparison in `rt-resident-switch-20261012-05`, but its IR
audit finds the benchmark body inlined into raw and boundary-managed routes.
Calling the same source routine did not isolate one machine-code loop. The
final fixture retains that body as a subprogram; `-06` executes 2,097,152
source calls per separate guest and compares all final values/state. Extraction
checks four calls to the two shared loops and no runtime calls inside either.
Earlier successful functional results remain in the attempt extract.

Both ordinary source call sites remain direct. Boundary work happens once per
4096-call entry, and measured batches include initialization, loop and entry/
syscall work. Compiled route medians differ by about +0.116/-0.087 ns per source
call across the two compilations. Four batches per version/route and a negative
difference do not prove zero overhead or a latency bound. Distinct private-
helper inlining also changes code quality independently of switching.


## End the operation interval before writing its observations

The [time-record migration step](../archive/experiments/rt-component-runtime/time-layout-analysis.md)
adds copy and closed-entry interval timings. Its first timed KVM pair writes the
layout timing CSV row before stopping the publication clock, so that field
includes observer output. The corrected pair captures the completion time
before writing any timing row. Both complete source/control histories and all
five runtime/component executable sections remain identical; the report labels
the earlier timing's scope rather than assigning the delta to compiled policy.

Raw `results/rt-time-layout-20261013-03/` retains the broader interval and
`results/rt-time-layout-20261013-04/` the corrected interval. Final publication
still includes management/test-run transport, and the closed-entry interval
includes the diagnostic rollback/retry and observations. Native and compiled
ordinary calls use different transports; scheduling and clock cost remain.
A corrected clock boundary does not establish an isolated instruction cost,
a speed ranking or a wall-time bound.

## Count execution separately from ordinary-call timing, October 15

The [RT generic-entry follow-up](../../experiments/rt-live/inline-analysis.md)
finds that its previous whole-call samples included BPF run accounting. That
accounting reads sched_clock and updates per-CPU statistics on every compiled
call. The common controller now first records execution, closes its accounting
descriptor outside the timed interval, snapshots both counters, runs another
BusyBox workload with the same published version, and checks the counters stay
frozen. Both separately booted arms retain the same function-graph observer.
Program-body run_time is never substituted for whole-call latency.

The first follow-up also reaches tracefs_d_revalidate during controller activity
but initially obtains no timing samples for it; the final run has only one
observer-window sample per arm. The workload itself does not access tracefs.
Program counts alone therefore
cannot credit workload coverage or supply its per-call cost. Report actual
entry execution, workload samples and available native/compiled comparisons
separately. Ordered counted/uncounted phases and separate guests still have
warmup and scheduling differences; their median difference is not an isolated
price for accounting or a call instruction. Standard BPF context and recursion
work remains, so this change establishes neither zero overhead nor a plain-call
execution path.

PX2's [controlled bound-entry measurements](../experiments/proto/archive/performance/bound-entry-cost/README.md) identify the clock-source confound behind WK's historical RT `randomize_page`110× ratio: the native guest used TSC and the compiled guest switched to HPET. WK's [corrected extraction](../history/wk-runs/wk-runtime-progress-20261015/analysis.md) retains the observed340/37,495/37,640 ns intervals, clears their unsupported ratio field, and preserves the clock controls as adjacent CSV. One-CPU source intervals vary80/130 ns on TSC versus20,655/45,875 ns on HPET, without/with the RNG observer; those intervals do not include the activation trampoline. Keep the separate+2.7 ns scalar binding fixture separate from original-entry coverage and RT's traced whole-call observations. No new WK guest or changed admission count follows from the correction.


## Direct scalar bindings and controlled clocks, 2026-10-15

The completed [clock attribution](../experiments/proto/archive/performance/bound-entry-cost/README.md) adds a separate native oracle and repaired per-call controls: 512 real-entry intervals and256 exact observed-RNG matches. Final TSC medians are180/230 ns native and70/115 ns compiled without/with the RNG observer; native observer transitions and compiled inner clocks are different brackets. On HPET the observer-enabled medians are38.240/38.155 us. Neither a cross-clock ratio nor these unequal instrumentation brackets prices activation.

The [typed scalar direct-call follow-up](../experiments/proto/archive/native-abi/link-call-directions/README.md) removes the earlier argument-frame adapter and compares the same loaded JIT target through fixed and switchable direct sites. Median differences below0.005 ns are quantization/noise, while paired p99s retain7.3–8.5 ns outliers. Native implementation contrasts of+0.30/−0.31 ns include code generation and layout. Four loaded import bodies contain an ordinary direct E8 call to the native symbol. These small scalar fixtures add no real Linux entry count or general context/effect proof.

The [outer-entry follow-up](../experiments/proto/archive/performance/outer-entry-cost/README.md)
observes720 actual source calls in separate original/compiled KVM guests.
The instrumented replacement's outer median is1.460–1.505us despite an
inner110–120ns timer. Removing its measurement wrapper saves389.5–450ns;
the remaining whole-entry contrast is255–310ns over separately run native
Linux. The common graph observer still perturbs both arms, so neither that
contrast nor outer-minus-inner is a pure activation price. Accounting stays
disabled while timing; execution is counted separately afterwards. The full
sampler's64-record capacity requires separating first64/all80/last16 calls.
Two attempted probe programs admit but cannot attach: the exact historical
image lacks kprobe events even after tracefs mounting. Those ENOENT attempts
give no timings; the existing function-graph interface supplies the final
observations without changing kernel configuration or verifier limits.

RT's matching-image review finds chunk0 native selects HPET while compiled
selects TSC; all13 executing functions lie in that chunk. The earlier claim
that both arms selected HPET was wrong. Function-graph durations use
sched_clock, so timekeeping endpoints alone do not invalidate those
instrumented observations. They also do not establish the maintainer's new
same-TSC cost requirement; keep that comparison unestablished until the
actual observation clock is retained for both arms. See
[the corrected analysis](../../experiments/rt-live/matching-analysis.md).

The [scheduler-body prototype](../../experiments/proto/archive/performance/sched-body-cost/README.md)
withdraws its first native/BPF comparison after finding that extracted native
code lacked the execution kernel's return thunk and IBT protection. Rebuilding
all63 native controls with matching hardening and the original frame policy
repairs that confound; old samples/modules remain compressed, outside final
CSV timings. Its63/135 coverage also contains59 trivial bodies, so a median
across that subset cannot price the other72 object/context bodies. Three
loaded copies and both call-site orientations consistently favor recovered
constant tables, but register-save removal has mixed signs. Keep code shape,
paired effect and whole-set coverage distinct; fewer BPF instructions or an
eliminated save alone does not establish a speedup.

The 2026-10-15 [real-task scheduler body study](../experiments/proto/archive/performance/sched-task-body-cost/analysis.md) preserves identical compiler-emitted bytecode when only a checked argument contract carries the actual producer's pointer proof. Normal verification then removes protected-read/NULL machinery (46 JIT bytes per body). Explicit LLVM NULL simplification emits identical final JIT bodies and supplies no second instruction-level saving. All five invalid NULL callers reject. Its 190-function source/frame census counts opportunities rather than costs: ten functions spill 20 slots/148B, but none is timed. Five new timings plus 62 historical scalar timings do not establish a complete ranking; PELT's later real-storage preparation refusal removes it from that admitted cohort. Raw: `results/proto-sched-task-body-cost-20261015-01/`; exact inputs, unchanged image code, tails and later cohort drift are retained in adjacent CSVs.

The 2026-10-15 [accounting-body comparison](../experiments/proto/archive/performance/sched-cputime-body-cost/analysis.md) identifies a large real compiler cost: replacing a 64-step division with a guarded ordinary 64-bit divide lowers four zero-high case medians from182–198 ns to32–34 ns. Native is27–30 ns on the same inputs and image; wide fallback remains184 ns. The outlined caller drops three LLVM spill slots, but outlining alone has mixed timing and the combined fast path also skips limb arithmetic. Its small median gain cannot be assigned solely to spills, especially when individual loaded copies reverse it. Single-call clocks are quantized around10 ns; batched values average a TSC pair per call rather than subtracting that floor. Raw `results/proto-sched-cputime-body-cost-20261015-01/` retains42,660 input/checksum/final-field records, all tails, normal admissions and unchanged-limit refusals.


The October15 [complete scheduler object cost/CSVs](../experiments/proto/archive/performance/sched-linked-body-cost/README.md) times63 globals from RT's unchanged135-original parent, rather than separately compiled scalar adapters. Separate matched-image TSC guests retain284,256 windows/3,190,320 calls:59 empty/constant bodies have averaged32-call median differences within±0.31ns, while individual-call samples lie on a much coarser clock grid and contain tail outliers. These are diagnostic callers, not real scheduler entry switches or a compiled BusyBox workload.72 originals remain untimed; static counts of48 NULL sites/nine native sites/72 spill bytes cannot rank their runtime costs.

The [October15 shared-entry readback/CSVs](../history/wk-runs/wk-runtime-progress-20261015/shared-entry-readback.md) distinguishes87 installed entries from six distinct compiled globals observed executing. Its native111/compiled87 arms have no per-call input snapshots, so their TSC-backed observer intervals supply no causal activation gap. This newer scheduler cohort is not pooled with the earlier isolated2-scheduler/13-BusyBox cohort. The same readback reproduces five paired scalar-view cost tables:0.94ns median getter savings coexist with placement variation in unchanged arithmetic controls. Set publication/rollback is separate from whole-call epoch drain and physical retirement.

The [RT real-entry scheduler run](../../experiments/rt-live/entry-analysis.md) exposed a separate timer-pairing bug: per-CPU fentry/fexit depth shared timestamps between preempted tasks and produced impossible idle spans. Those first costs are withdrawn. Pair by task and execution context, count unmatched events, and distinguish same-CPU spans without task switches from complete call latency. The repaired TSC-backed spans still include observation effects; compare captured equal scalar inputs where available and do not assign an unpaired median difference solely to the activation jump. The no-epoll guest also needs ordinary map-record collection; links can own observer programs after userspace objects close, avoiding descriptor exhaustion without changing verifier budgets.

The October15 [selector/query readback and32-table receipt](../history/wk-runs/wk-runtime-progress-20261015/query-selector-readback.md) reproduces two more controlled cohorts and joins names to97/135 historical timed bodies. Delaying iterator setup saves10.31ns on one node but adds a spill and loses1.88–2.19ns on the largest tested trees; inlining the actual checked argument reader saves1.56–2.81ns beyond ordinary cleanup while retaining its guard. Neither a removed helper call nor a cheaper short path establishes a universal speedup. Keep paired differences, unchanged controls, negative samples and real-entry counts separate; these fixtures add zero replacements.


The [October 15 coherent native boundary](../../experiments/p-asm-files/native-coherent-20261015.md)
measures three fresh direct-call diagnostic loads in one KVM guest. Every JIT
calls original `nop_func` with one `E8`, with no adapter; its native body is
`endbr64; ret`. At 4,096 calls, paired empty-loop deltas have medians
1.206/0.908/1.208 ns per call. The counter registers and loaded text placement
differ, and one 1,024-call pair reaches 22.364 ns per call. All 930 results match;
all samples, negatives and outliers remain. Zero adapter instructions does
not mean zero call latency, and loop deltas do not isolate instruction latency
or establish scheduler throughput. Raw: `results/p-native-coherent-20261015/boundary-cost/`.

The [complete native packet class/CSVs](../../experiments/p-asm-files/native-packet-class-20261015.md)
finds HPET at the end of its first guest despite prior TSC-backed measurements.
Retain that cohort separately. A timing-only repeat requests `clocksource=tsc
tsc=reliable` and records each loaded copy's clock before and after: the first
ordinary copy still spans normal `tsc-early`→`tsc` refinement. Exclude it from
stable-clock conclusions; two ordinary and three packet copies have TSC at
both ends. Their medians are0.908/0.908ns and8.484/9.085/8.784ns, respectively.
The latter includes the native bitmap body and validation, so it is not an
isolated adapter cost. All12 loads'3720 results match; the clocks, failed
receipt assumptions and every timing sample remain. Boot parameters and a
final clock read do not by themselves establish a stable measurement window.
Raw: `results/p-native-packet-class-20261015/packet{,-tsc}.output.tar.gz`.

The [RT locking-call observer repair](../../experiments/rt-live/timing-context-analysis.md)
finds370 native and338 compiled `double_rq_lock` entries/exits with no spans:
the timestamp key included normal preemption depth, which the source locking
API changes. Retaining IRQ/softirq/NMI nesting while excluding the low
PREEMPT_MASK bits pairs every315 native/360 compiled call in a fresh KVM run.
The same object/image/workload and separate windows keep attribution bounded;
large timing tails remain. Also identify the measurement boundary: JIT-entry
observation occurs after the binding jump and cannot price that jump or the
complete caller-to-caller call. No stateful function differential follows.

The [October15 complete register-class image/CSVs](../../experiments/p-asm-files/native-register-class-20261015.md) repeats the clock transition: the first diagnostic direct-call copy spans `tsc-early`→`tsc`, despite requesting reliable TSC at boot. Its results remain diagnostic; the final guest waits for the actual TSC clocksource and records it before/after all six copies. Matching direct calls remain one E8, with0.908/2.119/2.119ns paired4096-call medians across three copies. Those costs include loop/register/placement effects; packet costs include the actual native body and validation. No isolated adapter latency or original-kernel activation follows.

The October16 [instruction-by-instruction scheduler audit](../experiments/p-asm-files/scheduler-instruction-audit-20261016/analysis.md) reads actual JIT/native caller-path bytes without new timings. `cputime_adjust` has a 28-instruction loop repeated64 times and38 limb-multiply instructions, while its two source lock calls already resolve directly. An empty idle hook has only five extra stock entry/frame instructions; its earlier observer gap cannot establish hundreds of generated instructions. Removing two transparent native forwarders is host-equivalent but the unchanged full-object verifier refuses the per-CPU argument as untrusted. Keep that refusal: a speed argument does not establish pointer provenance. Raw contains both successful load-only dumps and the rejected candidate.

## A startup timing prefix missed later accounting work, 2026-10-16

EV's [real-entry accounting evaluation](../../experiments/eval/overhead/sampling-analysis.md)
first records native/unchanged/optimized cputime_adjust medians of40/40/40ns,
despite three ordinary guests showing20.2–31.6% lower getrusage workload time.
The first2,048-per-CPU windows precede most user-time accumulation and mostly
observe the source's early return. A separately executed full-run reservoir
changes the medians to40/240/40ns while preserving the entry/exit pairing and
exclusion rules; identical-code controls change workload time−1.8/+3.8%.
Raw `results/ev-eval-20261016-02/` retains both complete experiments and every
sampling total. This is an observed sampling bias, not a defect in the source
function or evidence that its first short path became slower. Keep startup
prefixes distinct from steady-workload distributions, and retain per-CPU totals,
excluded spans, instrumentation costs and the ordinary application result.
Reservoir samples still do not establish exhaustive tails or call-count-weighted
all-CPU quantiles. No original prefix result is discarded or promoted to a proof.


The [WK record-word readback/CSVs](../history/wk-runs/wk-sched-checks-readback-20261016T0701Z/record-checks-readback.md) recomputes all18 summary and18 paired medians from1134 windows. The guard's−0.303..+0.625ns differences coexist with−0.303..+0.313ns differences between byte-identical reference workers, so one short-window value cannot be a universal check price. This is one volatile task-field load fragment, excluding its scheduler body, and neither worker is native. The first reader incorrectly required36 total load rows; the source table also contains six intentionally refused callers with zero loaded functions. Correctly separate36 positive independently checked programs from those six negative contracts without dropping either. The corrected source-table arithmetic readback adds no KVM execution, production admission or real-entry price.

## Full-source call price versus installed-cohort cost, October16

The [EV18 WK readback and matched-cell CSV](../history/wk-runs/wk-runtime-progress-20261015/ev18-readback.md) cross-checks4 current full-source native/compiled memory cells,16 distribution summaries,40 command ratios and30 observer-cost ratios. The original predicate's30→40ns/30→30ns medians include tracing, pre-entry field warming and roughly10ns steps; equal medians do not prove zero production overhead, and context-switch exclusions do not bound interrupted tails. That source installs one entry, while the separate EV17 same-image272-entry matrix measures BusyBox1.173–1.558x. Keep these different installed sets and observation windows visible; neither result prices the current277-entry switch per call. No new WK compiler, KVM or timing run accompanies this source-table readback.


## A smaller driver selection does not enlarge a coherent cohort,October16

The [EV24 independent readback/CSVs](../history/wk-runs/wk-runtime-progress-20261015/ev24-readback.md) measures3 actual UART bodies in a4-entry selection while277 RT281 names stay native. EV23's coherent281 selection observes92 names in its different workload. Even on the same image,the separate observations cannot become95 simultaneous compiled entries or a new scheduler gain. The UART observer sees917,453 entries,2 context-switch exclusions and27,423 reservoir samples;preserve omitted durations and both identical loaded copies. Emulated I/O/context and tracing remain in the+150..5470ns median differences,not a universal compiler per-call price.


The [register-bridge instruction audit/CSVs](../experiments/p-asm-files/native-register-direct-20261016/analysis.md) initially counts329 fewer decoded instructions because llvm-objdump --disassemble-symbols also prints alignment padding beyond STT_FUNC sizes. Restrict code counts to the actual ELF function extents and label every excluded row:32 forwarding frames disappear with80 net fewer static instructions. For group membership,the same27-instruction native body replaces a3-instruction bridge plus that body;the first13-instruction delta included10 trailing int3 bytes. Static whole-path counts still do not price dynamic branches or per-call latency.


WK's [registered-frame readback/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/register-direct-readback.md) recomputes32 old bridge+native-body versus direct-entry paths:80 fewer static native instructions,all paths smaller. It keeps that separate from original eBPF admission/closure,activation and per-call price. The source's padding-inclusive329 is withdrawn;the final ELF symbol extents define80. The separate8463-interface P image still needs replay onto current SC/RT substrate,so a compiler landing alone does not install those machine-body changes in WK's8459 guest. Source raw had already retired after push;the readback is from committed extracts,not an invented new KVM replay.


The [eight string-interface handoff/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/string-contract-handoff.md) keeps native instruction/relocation equality separate from runtime cost and original admission. All8 additional __str interfaces retain original instruction counts and0 extra forwarders,but active coherent8459 guests have not registered them and four affected scheduler callers have not been measured with them. Family16,384 output pairs and17 controls cannot supply those missing caller/registration results or zero per-call nanoseconds.


## A favorable zero-hit control and another image,October17

The [EV36 WK call-span readback/CSVs](../history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/prior-image-call-readback.md) recomputes60 cells/122880 retained samples and20 original/native comparisons:previous-direction medians40/30ns,next30/30ns. These observed spans use earlier image1f andone memory entry,not current RT image9fee/338 functions. Tracing,warmed fields,rough10ns steps and31 excluded context switches prevent a complete-call-path or interrupted-latency bound. The ordinary locked4-worker control has0 target calls but a0.5740x revised/original workload ratio;the favorable time cannot be credited to replaced code. Keep that control alongside positive unlocked observations,anddo not infer compiler speed from changed-policy false returns. Compressed commands,actual samples andreader checks remain under `results/wk-sched-compiler-refresh-20261016T234507Z/sched/prior-image-call-readback/`.


The October17 [RT native direct integration/CSVs](../../experiments/rt-live/native-direct-analysis.md) applies P's inliner to the actual later RT image and compares complete old forwarder-plus-original paths with actual new entry extents. Thirty-two tail jumps and one packet call disappear;all33 paths shrink by92 static instructions in total. Only one retained graph has a static call into this class,and actual JIT export readback confirms its new target. That still supplies no original-call hit or nanosecond result. Native body copies also grow text while the originals remain. Keep all decoded instructions,origin groups,code-size trade-off and unknown per-function timing/hit cells together;the KVM workload differential and one16384-pair compiler family cannot establish33 separate Linux differentials.

## Crypto continuation and fixed historical cohorts,October17

The [completed EV42/WK continuation/CSVs](../../experiments/eval/crypto-continuation/analysis.md) adds actual encryption/authentication/decryption to the protected-memory loop. Unlocked crypto-pair benefit shrinks as payload work grows:46–55% at64B,about30% at1KiB,about6.7% at16KiB. Actual counters show original true/revised false returns only for unlocked loops;default-locked loops have0 target hits. Retain the0.836–2.002 unchanged-copy ratios and grant locked timing differences0 policy-benefit credit. These are conditional workload costs,not a per-call kernel compiler price or universal application speedup. Raw:results/ev-eval-20261017-42/. The historical two-control reader now selects its original two named arms explicitly;all11 saved CSVs reproduce byte for byte after the new policy/counter arms arrive. A later complete experiment must not silently enter an earlier control-only cohort.


The [current352-image entry replay/CSVs](../experiments/eval/linked352/analysis.md) retains legacy summary `observed:0` whilethe actual phase counters show154 fixed-window functions(65 scheduler). That field is not an aggregate ofthe entry-counter tables;derive execution coverage from the actual attached observers/hits and check their losses. The replay has126 recursion misses onthree already-observed spinlock bodies,so counts are lower bounds andzero hits do not establish unreachable functions.704 healthy loads/byte checks and32 completed jobs support coverage/switching checks,not a native per-call price ornew linking/admission gain.


The [354-image physical readback/CSVs](../history/wk-runs/wk-runtime-progress-20261015/linked354-readback.md) distinguishes all352 unchanged object/authority pairs from24 changed prior IR inputs(328 unchanged full triplets). A changed typed-IR input orre-emission doesnot itself establish changed emitted code. The image/registration stillchanges to8517,so old8fea entry-hit counts do not transfer evenwhen those prior emitted pairs areidentical. Freshly resolved site records andactual native registration remain separate facts.


The [358-function replay/20 CSVs](../experiments/eval/linked358/analysis.md) observes154 fixed-window bodies including66 scheduler functions,butnone ofthe6 newly installed names. Link-count gain isnot measured execution gain. Seventy recursion misses remain lower-bound limitations. The earlier352-image replay alsoobserved154 total but65 scheduler;one newly observed task_tick_stop andone absent pcpu_next_md_free_region showwhy equal aggregate counts do not imply identical exercised code orcausal compiler progress. The changed image/windows prevent attributing that membership difference toone rule.


The [364-cohort timing setup andselected-name CSV](../history/wk-runs/wk-linked364-costs-20261017T051226Z/analysis.md) corrects its initial descriptive count15 toall16 actual selected names,including group_balance_cpu. The unchanged controller selection comesfromthe actual manifest join,not fromwhich earlier functions retained spans. A zero-sample orzero-hit function isstill selected;keep membership,execution andretained-sample denominators separate. No guest outcome orcost isclaimed bythis setup check.


The [completed364-cohort cost study/CSVs](../../experiments/eval/linked364-costs/analysis.md) reusesall364 retained graphs in8 reversed-order native/compiled ordinary/observed boots. Its14/16 selected native/compiled span comparisons andΔ-440..425ns medians includeobserver/body/callee effects andunpaired dynamic inputs. They do notisolate resolved-entry binding cost. Ordinary-job ratios andcold switch request times remainseparate;zero timing samples areunmeasured,notzero cost. Allsamples/exclusions andindependent loaded-copy cells remainvisible.

RT BusyBox address-entry readback (2026-10-17): local LLVM LBB symbols can
truncate both a handwritten body scan and symbol-only llvm-objdump output.
Disassemble complete .text and select decoded PCs by the actual nonzero
STT_FUNC value/size. The corrected actual-root BPF counts are93/88 and57/56;
static JIT category counts remain distinct from path frequency and call cost.
[Evidence](../../experiments/rt-live/busybox-abi-analysis.md).

The [October17 payload/register correction and CSV](../experiments/p-asm-files/jit-sidecar-registers-20261017/analysis.md) traces extra scheduler saves to metadata, not source liveness: a KOperation sidecar's `dst_reg` holds a payload nibble, so values6–9 falsely mark callee-saved registers. The existing x86 JIT now skips that non-emitting instruction while retaining the complete instantiated-proof scan.256 real payload/register combinations retain every actual save;16,384 GS/proof comparisons pass in KVM. Five unchanged scheduler bodies lose10 instructions/20 bytes, with8 entries still linked together; no timing conclusion follows. The JIT-info size query also returns other nonzero counts: construct a fresh second request containing only buffers/counts actually supplied, or an unbacked count yields EFAULT. Initial harness stops and the diagnostic loader's different allocated map addresses remain explicit; remaining original-body instruction comparisons resolve real branch/call relocations.


The [WK agent-loop order control](../experiments/eval/agent-evolution/order-control/analysis.md) retains four real KVM boots and seven windows/version in both orders. Selected original→proposed medians are5338→821ns/pair in candidate-first order and5692→731ns/pair in original-first order;the unselected process also shifts5456→3167 and6641→2245ns/pair while its original behavior remains. A co-running control retains contention/history effects;unchanged behavior does not imply unchanged timing or supply a clean subtraction. Both bounded keep decisions survive,but neither is an isolated call price or a general speed claim. Reversing the schedule also ends on original code:the controller explicitly republishes the kept candidate before its final observation,and the actual entry bytes and three-VMA behavior confirm that state. All594 checks/31 entry-byte checks pass;the malformed body refuses twice. Raw:`results/wk-agent-order-20261017T080625Z/`;the linked analysis and adjacent CSVs retain all windows and decisions.


The [held-process pressure follow-up](../../experiments/eval/agent-evolution/pressure/analysis.md) tests the bounded source proposal rather than reusing the older unbounded policy's resource conclusion. Separate native/compiled KVM boots complete8,832 protection pairs and preserve39,744 sentinel comparisons. At8 regions/8 maps of headroom and512 regions/512 headroom,the proposal leaves baseline VMA counts and the resource agent keeps it;at32 regions/24 headroom,it adds8 region VMAs,so the zero-additional-metadata objective rolls back. Ordinary original-code calls on the same retained mappings repair that range before unmap;code restoration alone is not an inverse. Guest map limits37/101/1549 restore to65530,with no verifier-budget change. These finite availability controls qualify the different earlier unbounded-policy ENOMEM result;they establish neither universal success nor a new timing benefit. Raw:`results/wk-agent-pressure-20261017T081512Z/`;all observations and actual code/limit readbacks are in the linked CSVs.


The [WK real-entry call spans](../experiments/eval/agent-evolution/call-spans/analysis.md) retain260,000 accepted calls/8,448 reservoir samples in two shared-anon/direction/result strata. Native retained medians are30ns;plain compiled and the router's original path are30–40ns,with three resident copies/form. Equal rounded form medians do not price the current-task helper or selector at zero. Input reads warm fields before timing;tracing and checked callee work remain inside the span,and64 samples per CPU/state/window cannot establish a precise p99. Whole-pair unobserved controls retain separate-guest disturbance instead of supplying a subtraction. All377 primary checks/24 entry-byte checks pass;the failed native-observer coexistence boot supplies no compiled timing. Raw:`results/wk-call-spans-20261017T082506Z/`;the linked distributions,strata,exclusions and copy exports retain the evidence.


The [PoC8 matched measurement](../../experiments/eval/agent-evolution/matched/analysis.md) uses the same CLOCK_MONOTONIC reader for ordinary calls,publication API latency and workload windows. All310 within-guest fresh-call records share mapping limit65530,total maps17,and three read-only-middle data VMAs;native/unchanged/proposed medians are1660/1710/1140ns. These are whole mprotect syscalls,not predicate-only prices. Three resident compiled pairs separate copy variation. Hot-version switching takes1.754ms median,while native restoration takes163.589ms median/224.287ms maximum;do not hide teardown in an amortized per-call price or call synchronous API latency a whole-machine pause. The changed call's28.381µs maximum and native-oracle workload variation remain,despite its lower median loop cost. Both boots pass4798 checks/9 entry-byte observations;the matched logical inputs are not a universal shared-object equivalence proof. Raw:`results/wk-matched-20261017T083829Z/`;the linked CSVs separate all three metrics and retain regressions.


The [PoC8 switching continuity follow-up](../experiments/eval/agent-evolution/switch-continuity/analysis.md) separates synchronous restoration latency from an unselected process's progress. In two KVM boots all12 restoration requests contain completed ordinary mprotect pairs (134 total), although the controller waits28.4–124.4ms; the largest clipped worker completion gap is4.146ms, against4.232ms in native baseline windows. This is evidence against treating the entire API interval as a continuous stop of that worker, not a machine-wide stall bound or attribution of the underlying wait. The worker requests200µs nanosleeps but actual median start-to-start cadence is4ms, so most1–2ms cold/hot requests have no complete sample and remain unresolved. Requested timer intervals do not establish measurement resolution. No cause or repair is inferred from the different earlier restoration tail. Raw:`results/wk-switch-continuity-20261017T084920Z/`;all36 publication requests and entry-byte checks,308 controller checks,full compressed pulse rows and baseline distributions are retained.


The [dense PoC8 follow-up](../experiments/eval/agent-evolution/switch-continuity-dense/analysis.md) replaces the sleeping worker with a userspace clock wait and periodic yield, reaching a measured 20.051µs median cadence in both KVM boots. All 36 publication requests contain completed worker pairs; largest clipped completion gaps are 0.211/0.214/0.380ms for cold/hot/native restoration. A larger 1.120ms gap occurs before a request and is retained without attributing it to publication. Native restoration still takes 220.5ms median/228.7ms maximum. Denser sampling answers the earlier missing short-window observations but changes the load profile: neither the restoration distribution nor smaller sampled gaps establish a causal kernel improvement, machine-wide pause bound or isolated call price. The two boots pass 308 checks and 36 entry-byte checks across 655,464 worker pairs; the full raw series stays compressed and the bounded tails are committed. Raw:`results/wk-switch-continuity-dense-20261017T085557Z/`.


The [plain/routed original call-cost control](../experiments/eval/agent-evolution/call-cost-control/analysis.md) retains three resident copies of each real body and repeats native labels in two sham boots with all entries unlinked. All 4,536 fresh ordinary calls match their boot's recorded page size,address,map limit,total maps and three-VMA input key. Plain compiled mprotect medians are 1.710/1.690µs versus native 1.610/1.600µs in the active boots; routed originals give 1.700/1.670µs. Yet per-copy routed-minus-plain medians reverse from−150 to+130ns,and native-only sham labels differ from−20 to+30ns. Thus a smaller pooled routed median does not price its current-task helper/load/branch at zero or justify subtracting another boot as noise. Adjacent native medians and every signed copy contrast remain;empty clock brackets have30ns medians with larger observations left unattributed. The 40.990µs plain-call and34.791µs native-bracket maxima stay visible. Four KVM boots pass45,536 checks/48 entry-byte checks;raw:`results/wk-call-cost-control-20261017T091006Z/`.

The [horizon-aware agent follow-up](../../experiments/eval/agent-evolution/horizon/analysis.md) measures whole controller episodes instead of projecting usefulness from loop savings alone. In two KVM boots all proposal loops save time, but32/8192-pair full episodes lose14.6–98.2ms by boot/horizon median after publication, checks and native restoration. The262144-pair episodes save175.6–275.1ms. A preceding pilot predicts all18 measured benefit signs and keeps only six long tasks; charging its actual cost once per copy leaves7.0–164.1ms descriptive savings across that copy's three evaluation horizons. Preloaded composition/admission remains excluded, and native brackets/variation remain visible. Restoration ranges6.5–146.6ms in this different sequential workload; comparison to the earlier dense worker does not establish a kernel improvement. Post-restoration control work checks cleanup/baseline only: it cannot demonstrate unselected execution during an active proposal. All1,544 checks/180 entry-byte observations pass;raw:`results/wk-horizon-20261017T093520Z/`.

The [matched per-task placement study](../experiments/eval/agent-evolution/task-placement/analysis.md) repairs a measured scope mismatch: RT's first native sample prepared its adjusted hint outside timing while compiled policy adjustment remained inside. Two new KVM boots include native adjustment in the policy-plus-mmap bracket and retain prepared-native syscall costs separately. All 4,464 successful mappings match their recorded input key; 35,794 checks pass. Pooled native/compiled medians are 1.280–1.310/1.320–1.370µs, yet signed per-size/per-copy differences span −590..+800ns and larger tails remain. Matching semantic work does not isolate framework price: native adjustment is a userspace call, compiled adjustment is inlined, and both arms already contain the per-task dispatch substrate. A no-selector component and smaller pooled cost cannot establish zero dispatch overhead or causal policy benefit. All 12 graph instances release; raw:`results/wk-task-placement-20261017T094300Z/`.

The [native-path control](../experiments/eval/agent-evolution/native-entry-cost/analysis.md) removes all BPF loads/selections and executes the same static controller on the retained preceding/task-entry/task-entry/preceding kernels. Four KVM boots pass15,892 checks over2,167,024 scheduler-priority queries and744 input-matched successful mappings. The4096-call query windows give signed task-minus-preceding median differences−4.031..−1.441ns/call, while single-call windows span−20..+10ns and allocation medians span−670..+390ns. Every batch size, native tail and positive regression remains. Both kernels are frozen L1 bundles with other relink/state differences, so these comparisons neither isolate the table-pointer instruction nor establish a compiler speedup. The earlier native/compiled study already had task dispatch in both arms and cannot supply this negative control. Raw:`results/wk-native-entry-cost-20261017T095109Z/`; [clock-interface evidence](../../docs/dev/lessons/early-boot-timing-resolution.md) stays separate from cost attribution.

The [per-task agent loop](../experiments/eval/agent-evolution/task-agent/analysis.md) profiles actual alignment retries, freshly composes the scalar proposal, verifies both real bodies and publishes chosen-process versions through the existing native task-entry service. Five of six legacy trials keep the one-mmap proposal against a two-mmap original;the stricter stronger-native objective rejects all six because a prealigned native client already needs one mmap. This preserves a useful unchanged-client result without inventing a universal OS advantage over a changed native client. A kept long evaluation is nevertheless1.070× its sequential native control despite a favorable pilot. Retain that adverse window:call-count reduction is real,but five training windows/different process histories do not establish a causal speedup or reliable future timing forecast. Three final KVM boots pass2,735 checks over6,824,704 aligned allocations;12 graph releases pass. Cold composition,verification,profiling and training costs remain separate from the steady ratios. [The native variadic-ABI defect](syscall-vararg-word-width.md) has its own evidence;it changes no verifier/BPF body. Raw:`results/wk-task-agent-20261017T100419Z/`.

The [same-task agent holdouts](../experiments/eval/agent-evolution/task-agent-holdout/analysis.md) address the preceding different-process timing ambiguity with original/proposal/original windows on the same selected task. Two real KVM boots re-admit the exact same bodies and pass4,602 checks over9,143,040 aligned allocation units. Five favorable legacy pilots yield four final keeps after one automatic post-pilot rollback:one later trial takes275.235ms versus276.472ms before and265.350ms after despite fewer actual mmap calls. It exceeds the following original window and fails the required margin against both. A rejected pilot later passes every holdout and remains rejected under the declared conservative rule. Require all three holdouts to beat both neighbors by more than5%,rather than letting a favorable bracket average hide an adverse adjacent baseline. This finite criterion is a decision rule,not a general profitability proof:order/history and host interference remain,validation costs are retained,and no full cold-start net saving is claimed. The stronger prealigned client still rejects all six cases because it already makes one mmap/unit. Raw:`results/wk-task-agent-holdout-20261017T102558Z/`;adjacent pilot/holdout/final/selection/cost CSVs retain the evidence.

The [qualification-cost readback](../experiments/eval/agent-evolution/task-agent-cost/analysis.md) finds that all four kept same-task candidates spend5.32–5.59s in observed training/holdout qualification,while only65,536 allocations remain. Extending the slowest observed gain projects3.18–6.19million units to pay back;this is a rate forecast,not measured counterfactual profit. The [cost-aware live agent](../experiments/eval/agent-evolution/task-agent-payback/analysis.md) then measures setup/loading plus qualification before selecting the version. In one new KVM boot,two timing-qualified candidates project83.6/105.3ms of remaining saving against roughly5.7s of qualification,and the actual agent rolls both back. A third fails a timing holdout;all2,301 checks and six graph releases pass. Charging the first-copy setup once and shared-session qualification per alternative preserves actual costs without summing overlapping objectives. The gate prevents a false short-task profitability claim,but qualification is already sunk:it does not recover that work or implement optimal pre-screening. Host composition/startup and future drift remain outside the measured guest cost. Raw:`results/wk-task-agent-payback-20261017T103530Z/`;cost-decision,timing/request and full workload CSVs retain the evidence.

The [calibration-reuse agent](../experiments/eval/agent-evolution/task-agent-reuse/analysis.md) pre-screens three short tasks before qualification;the first completes before loading any views. Three longer tasks locally recheck the prior's optimistic two-copy rate. The first fresh sample refuses it and the complete episode loses311ms against the faster native neighbor. Two kept longer episodes save1.222/0.779s against their faster neighbors,including local preparation,actual selections/work/restoration;all cohort loading is charged inside the first long episode and graph retirement inside the last. Their signed sum after the refused episode is1.690s,not a causal or lifetime-profit estimate:creating the prior calibration is excluded. The cold short's native-before bracket is unusually slow,and all skipped short episodes exceed their faster native neighbor despite favorable/equal-looking means. Retain both baselines and actual zero qualification rather than calling that mean an optimization gain. One KVM passes531 checks over10,065,600 allocations and releases six graphs. Fixed order,shared-host/history and future drift remain;cached positive measurements cannot authorize execution without real admission and a fresh local check. Raw:`results/wk-task-agent-reuse-20261017T104325Z/`.


The [mmap workload-change agent](../experiments/eval/agent-evolution/task-agent-regime/analysis.md) passes2,976 checks in two KVM boots:four initial keeps later become four actual post-deployment rollbacks,while two pilot refusals remain separate. All aligned-input monitor trials lose the fewer-call benefit (one mmap in both versions),independently of timing. Forward copy2 still shows the forecasting limit:observed steady saving144.522ms is below306.374ms initial qualification,with270.190ms later monitoring also spent. The strict local timing/payback gate had passed;restoring code cannot refund that measurement work. Retain the [signed loop comparisons](../experiments/eval/agent-evolution/task-agent-regime/legacy-comparisons.csv),both qualification costs and every initial refusal. The raw `results/wk-task-agent-regime-20261017T114723Z/` keeps actual decisions/switches;this is scoped feedback on the same no-hook component,not a new component or net lifetime-profit claim.


The [early-refusal qualification measurement](../experiments/eval/agent-evolution/task-agent-shortcircuit/analysis.md) stops an agent measurement after a required conjunct has failed; it never shortens source work or the three trials needed for acceptance. Four KVM boots pass5,268 checks/24 releases with all eight useful windows per copy unchanged. Aligned monitoring executes9→3 trial rounds per boot (110,592→36,864 selected allocation units), with actual total wall773–776ms versus252–257ms. Report exact avoided measurement work separately from elapsed differences across distinct placements/histories. All11 initial keeps later roll back;one full-reverse candidate passes timing/call tests but refuses projected605.271ms saving against669.056ms charged qualification. Cold load varies153.825–499.766ms and remains charged once per boot;total qualification differences cannot be assigned solely to early refusal. The previous145ms-versus306ms forecast miss remains evidence. Raw:`results/wk-task-agent-shortcircuit-20261017T120155Z/`;the cost,call,decision and signed-workload CSVs retain all arms.


The [matched guest-episode experiment](../experiments/eval/agent-evolution/task-agent-episode/analysis.md) compares complete same-task native-before/agent/native-after jobs, not steady legacy work against an incomplete native job. Every form completes1,179,712 useful allocation units in the same L/N/N/L sequence. Initial qualification, monitoring, selections and restore stay inside the agent wall; actual cold graph loading is charged once to the first copy and final release once to the last. In two KVM boots,5/6 charged episodes have positive signed differences; per-boot sums are+1.457/+3.637s against each copy's faster native neighbor. The refused first forward copy loses828.467ms; it remains in the sum. The five initial keeps all later roll back after the input change. All2,724 checks/12 graph releases pass. Lifecycle charges are separate measured intervals, not a fabricated continuous span, and qualification is not charged twice. Controller build4.625s is a host diagnostic; component composition, startup and common setup remain outside the result. Thus these are scoped guest-episode observations, not net agent-lifetime profit or causal savings. Raw:`results/wk-task-agent-episode-20261017T121409Z/`; the episode, cost-component, native-work-match and phase-scope CSVs retain the evidence.


The [mmap task-entry continuity experiment](../experiments/eval/agent-evolution/task-switch-continuity/analysis.md) closes an image/component mismatch in the switching evidence: the earlier dense worker used the predicate kernel, not the current4ef mmap task-entry kernel. Two real KVM boots pass768 checks/12 releases over61,654 native worker pairs, with20.051µs median start cadence. Yet no complete pair fits inside any of48 short selections;seven completions occur inside seven windows and all four cold-load/retirement windows have complete pairs. A41.209ms full completion gap overlaps several selections, while the largest per-selection clipped gap is only15.271µs. Clipping a short request cannot bound the full gap or establish causation; retain complete/partial/zero observations and the full tails. An independent all-gap walk matches all56 interval projections. Separate backing-page writes avoid a data race but do not eliminate shared-file lock contention or shared-host scheduling; neither cause is established here. This extra CPU1 workload cannot be used to claim improved publication latency or a machine-wide pause bound. Raw:`results/wk-task-switch-continuity-20261017T122436Z/`;the interval, distribution, tail and readback CSVs retain the measurements.


The [eight-boot observer control matrix](../experiments/eval/agent-evolution/task-switch-matrix/analysis.md) changes only the native observer cadence and backing-file sharing,using one controller and unchanged component objects/image. Actual inode/device pairs confirm shared versus separate files. Unpaced medians5.200–5.400µs versus20.051µs improve sampling density,but complete-pair coverage remains1/48 paced-shared,0/48 unpaced-shared,6/48 unpaced-separate,0/48 paced-separate. Across192 selections,185 have no complete pair;62 completions occur in55 windows,and15/16 lifecycle windows have complete pairs. The largest full gap198.295ms is in a separate-file native baseline-after window;it cannot be assigned solely to publication or shared-file contention. Keep the earlier41.209ms gap and both configuration orders. Continuous sampling retains logging/yield and changes load,so neither its cadence nor its cross-boot differences price framework overhead or establish a global pause bound. All3,100 checks/48 releases pass over416,255 worker pairs;an independent all-gap walk matches224 intervals. Raw:`results/wk-task-switch-matrix-20261017T123358Z/`;matrix/arm summaries,full tails,configuration keys and interval readback retain the evidence.


The [shared-mm agent episodes](../experiments/eval/agent-evolution/task-agent-shared-mm/analysis.md) retain a stronger native-control topology: distinct process groups share the actual CLONE_VM address space, demonstrated by a child write to the parent's private stack marker. The child uses raw syscalls; the measured binary's inlined control body has zero direct calls or FS/GS operands, avoiding shared libc/TLS state. All2,620 checks and12 releases pass in two KVM boots, but five local keeps and subsequent rollbacks produce only2/6 positive charged episodes against the faster native neighbor. Forward sums+1.323s while reversed sums−0.651s; all three reversed kept episodes lose157.5–252.4ms despite satisfying the earlier local forecast. The first reversed native-before episode takes14.222s versus9.349s after, so averaging neighbors would mask its later loss. Keep both neighbors, order and every refusal rather than upgrading a local gate into a reliable future-profit claim. Common backing/CLONE_VM setup, composition and startup remain excluded; sequential task work proves no concurrent VMA compatibility or machine pause bound. Raw:`results/wk-task-agent-shared-mm-20261017T125109Z/`; signed episode, cost, native-work and sharing CSVs retain the evidence.


The [two-export memory-component experiment](../../experiments/eval/agent-evolution/task-agent-component/analysis.md) distinguishes view counts from graph costs: six immutable task views own twelve independently verified mmap/munmap graphs per boot, not six. Three KVM boots pass2,982 checks/36 releases; a separate probe boot observes960 compiled calls to each export with no native-control hits. Probe durations remain outside the two uninstrumented primary episode tables. Counting admission/release records per actual export preserves both bodies and costs without treating a view as one verification unit. Five of six charged episodes have positive signed differences,with forward/reversed sums+2.185/+0.757s;the first reversed refusal loses1.068s and remains charged. The prior single-export shared-mm reversed sum−0.651s is not replaced or causally repaired by this new cohort:copies,entry sets,histories and shared-host effects differ. Native state ownership,scripted scalar policy,unpriced composition/startup/common setup and unresolved isolated call price remain. Raw:`results/wk-task-agent-component-20261017T130126Z/`;component-view,observed-entry,signed-episode and cost CSVs retain the evidence. The generic cold loader only exposes already resolved export metadata and configurable diagnostic observation start;its existing defaults and ordinary-call dispatch remain.


The two-export follow-up also exposes an entry-witness accounting gap: the canonical ledger already credited munmap as linked but its common-cohort/EV364 readers left it unwitnessed,despite the separate per-task component counters. An explicit task-component reader now joins selected PID,positive compiled counts,real admission/export metadata and all graph releases;native-control PID substitution,altered counts and missing release records refuse. This adds the munmap witness without counting versions as new original names or converting probed spans into per-call cost. [Controls](../../experiments/wk-whole-kernel/linked-coverage/component-controls.csv), [actual entries](../../experiments/eval/agent-evolution/task-agent-component/observed-entry.csv);no new KVM is needed for reconciliation.


The [matched two-export ordinary-call experiment](../experiments/eval/agent-evolution/task-component-cost/analysis.md) times real mmap and munmap separately; the previous mmap-only component left munmap native despite recording cleanup durations. Five KVM boots pass58,640 checks/60 graph releases across4,500 mappings;the short probe boot witnesses18 compiled calls to each export,excluded from primary cost tables. Native/original/proposal mmap medians are1.270–1.280/1.330/1.340–1.360µs;munmap gives3.490/2.430–2.550/3.490–3.521µs. Yet munmap's signed copy/size contrasts span−75.747..+145.925µs and native-only sham labels span−141.229..+249.611µs;the largest native munmap is4.502ms. The unchanged munmap object appears under both compiled labels,so a smaller pooled median is no evidence of a changed algorithm or zero selector cost. Retain every size/copy,both native neighbors and all tails;never subtract separate sham boots as a stationary noise estimate. Exact visible arguments,VMA counts,endpoint contents and CPU checks do not establish identical hardware-cache/page-table state. Native/compiled arms already share the task-entry substrate;isolated binding price and machine-wide pause remain unmeasured. Raw:`results/wk-task-component-cost-20261017T131417Z/`;per-arm sample,grouped-check,size,contrast and observed-entry CSVs retain the evidence.


The [same-guest live proposal experiment](../experiments/eval/agent-evolution/task-agent-live/analysis.md) closes a preloaded-source cost gap: actual native retry observations precede host scalar composition, serial delivery and verification in the same running kernel/PID. Four KVM boots pass3,523 checks/48 releases;the observed boot witnesses960 compiled calls to each mmap/munmap export. Adjacent guest CLOCK_MONOTONIC intervals include profiling/preparation,waiting for host composition/upload,and admission;primary cold walls are3.129/2.461s. Host command walls near110ms are nested inside1.791/1.615s guest waits,which also include polling and ASCII-serial transport;do not sum clocks or call the wait a compiler-only/production-delivery price. Four warm keeps later roll back and4/6 charged episodes have positive signed differences,but forward/reversed sums are−1.436/−0.314s against the faster native neighbors. First refusals lose3.525/3.001s and remain in those sums. Startup,common backing/clone setup and installed compiler/harness builds remain excluded,so no lifetime-profit or causal claim follows. The fixed observation-to-template heuristic is not LLM search or general OS evolution. Wrong arrived bytes and a removed first cold charge both refuse offline extraction;the default launcher also passes its separate old-controller KVM control. Raw:`results/wk-task-agent-live-20261017T133652Z/`;live-arrival,compilation,signed-episode,cost-partition and five-question CSVs retain the evidence.


The [matched live artifact-delivery comparison](../experiments/eval/agent-evolution/task-agent-transport/analysis.md) uses one controller and identical freshly compiled proposal bytes on the same kernel,with all waits still charged. Primary hex/buffered-binary guest waits are1.978–2.059/0.937–1.347s;both explicitly use raw termios and unmultiplexed `-monitor none -serial stdio`. Binary halves payload wire bytes and changes consumer buffering together;these observations do not isolate each effect or establish a production transport price. Native profile and admission walls vary too. Five KVM boots pass5,798 checks/60 releases;one separate probe boot witnesses960 compiled calls per export. Eight warm keeps later roll back,but all four charged boot sums remain negative:hex−1.640/−2.611s,binary−0.231/−1.252s. First refusals lose2.313–4.467s;keep both native neighbors,all copy outcomes and every cold phase. Lower delivery wait does not imply net useful agent evolution or causal savings across sequential shared-host boots. Installed tool/harness builds,startup and common setup remain excluded. The generic artifact framing stays on the control plane;the ordinary verifier still checks the actual bodies and no ordinary call gains code. Raw:`results/wk-task-agent-transport-20261017T135240Z/`;live-arrival,compilation,signed-episode,cost-partition and five-question CSVs retain the evidence.


The [on-demand verification measurement](../experiments/eval/agent-evolution/task-agent-demand/analysis.md) loads only four required graphs at each copy’s qualification instead of twelve before its first decision. Five KVM boots pass5,838 checks/60 releases;the separate observed boot witnesses960 compiled calls per export. Every deferred load stays inside its actual qualification and agent episode;the cost partition subtracts the measured interval before displaying it separately,so moving verification neither omits nor duplicates its charge. Three append-only batches retain all twelve real metadata records at stable indices;duplicate/outside ranges refuse. Restore native selection before diagnostic loading to keep control-plane loader syscalls out of workload counters. Demand admission totals363.125/639.522ms versus eager323.989/293.229ms,with repeated manifest/native-BTF setup included. All four charged boot sums remain negative:eager−1.715/−0.675s,demand−0.489/−0.856s. Fewer graphs before a decision is not itself lower total cost or net-positive usefulness;sequential shared-host orders do not establish causality. Wrong arrived bytes,a removed first cold charge and a later load moved outside qualification all refuse offline extraction. Raw:`results/wk-task-agent-demand-20261017T141620Z/`;admission-placement,cost-partition,signed-episode and negative-control CSVs retain the evidence.


The [cold-inclusive task-horizon study](../experiments/eval/agent-evolution/task-agent-cold-horizon/analysis.md) changes requested useful work rather than omitting the first proposal cost. Five included KVM boots pass5,736 checks/60 releases:524,288-unit horizons sum−2.228/−1.044s,while2,097,152-unit horizons sum+7.804/+4.552s against each copy’s faster native neighbor. All profile/compose-delivery/admission/qualification/work/monitor/restore/retire costs remain charged;only installed tools,startup and common setup are excluded. Nine local keeps later roll back,but the first reversed long kept episode still loses330.438ms despite its positive local forecast. Longer requested work can repay cold cost in these observations;pooled positive boot sums cannot hide a kept loss or establish reliable future/causal profit. Per-copy forecast/outcome and both native neighbors remain. One additional KVM passes1,392 functional checks/12 releases but changes tsc-early→tsc,so all its timing is excluded;the[existing clock lesson](../../docs/dev/lessons/early-boot-timing-resolution.md) records the generic startup fall-through repair. Four offline controls reject wrong horizon metadata,a mismatched native useful job,a wrong decision horizon and a removed first cold charge. Raw:`results/wk-task-agent-cold-horizon-20261017T143328Z/`;horizon-work,forecast-outcomes,clock-readiness,cost-partition and excluded-attempt CSVs retain the evidence. No new source algorithm or distinct linked name.


The [native-profile preflight measurement](../experiments/eval/agent-evolution/task-agent-preflight/analysis.md) separates refusing an unhelpful proposal before composition from rejecting it after verification. Six KVM boots pass2,122 checks/48 releases. An already-aligned native profile uses4096 calls/0 retries;two preflight boots therefore emit no host compilation event,load0 graphs and stay native. Forced controls retain the same observation but compile/load12 graphs each before their fewer-call trial fails. A raw-hint control observes4096 retries and does propose/verify through the same helper;the separate probe witnesses960 calls per compiled export. Actual cold walls are200–216ms for abstention versus1.744–2.063s for forced preparation,but all four complete charged sums remain negative:preflight−0.572/−0.376s,forced−2.237/−2.527s. Avoided invocations/loads are actual counts;cross-boot elapsed differences do not isolate a compiler price or establish causal/net lifetime profit. Profile cost stays charged even when no object exists. Zero observed retries closes this retry-removal call-count objective,not every possible optimization or future workload. Raw:`results/wk-task-agent-preflight-20261017T150128Z/`;profile,preflight,cold-cost,signed-episode and reader-control CSVs retain all cases. No kernel or ordinary-call path changes.


The [PoC8 acceptance readback](../../experiments/eval/agent-evolution/acceptance/analysis.md) reconciles four same-image/same-clock studies without treating them as one cohort. The switching matrix is mmap-only, while the later ordinary-call/usefulness component has mmap and munmap; its progress observations cannot establish a pause bound for the latter. All24 charged episodes and144 signed call contrasts remain, including the330,438,400ns kept loss. Seven host controls catch omitted profile charges, unequal useful work, native-only sham labels promoted to compiled calls, in-window completions promoted to complete pairs, admission credit on abstention and a changed clock. Source clocks and cold/episode/retirement sums reconcile independently; matching clocks alone does not match compiled objects or boot history. Raw host receipt:`results/wk-open-image-20261017T055349Z/poc8-acceptance-readback.json.gz`;no new KVM or whole-image credit.


The [profile-size experiment](../experiments/eval/agent-evolution/task-agent-profile-size/analysis.md) reduces the agent’s observation work rather than changing useful jobs:64 versus4096 native allocations,with65536+64 useful units unchanged. Six KVM boots pass2,004 checks;all12 actual graphs release. Primary short profiles take9.916/10.964ms versus215.743/345.145ms for full profiles,yet every primary charged sum remains negative (short−0.324/−0.237s;full−0.468/−0.302s). A separate actual N→L control observes0 retries in its64-unit prefix,declines compilation,then all196800 selected useful units retry once. Smaller observation cost is neither future representativeness nor net profit;4096 samples would not establish immunity to a later shift either. The positive64-retry probe still composes/verifies and witnesses960 mmap+960 munmap compiled calls. Four offline reader controls refuse opportunity-bit,unexpected-artifact,missing-profile-charge and mismatched-useful-job corruption. Raw:`results/wk-task-agent-profile-size-20261017T152707Z/`;profile-cost,shift-control,cost-partition and signed-episode CSVs retain all outcomes. Default4096 CLI still builds;old32 generated preflight CSVs reproduce. No kernel/verifier/budget change or new component credit.

The [historical execution-witness correction](../../experiments/wk-whole-kernel/linked-coverage/analysis.md) catches an accounting loss when RT changes its sampler: batch23 records positive compiled calls to `__try_to_del_timer_sync`, while batch24 retains its checked binding but reports calls as unmeasured. Reading only the latest cohort had dropped this accepted name from the “any wave” witness union. Recheck the earlier cohort's activation, entry bytes, native-equal completed workload and full restoration, then retain its positive count and source run. Intersect historical witnesses with the current accepted linked union; nine native-text variants withdrawn after review must not return merely because an earlier guest linked them. The adjacent execution-history and control CSVs retain the correction and negative controls. Raw host evidence:`results/wk-open-image-20261017T055349Z/linked-execution-history-readback.json.gz` and `linked-execution-history-tests.json.gz`;seven host methods pass,zero new KVM calls. A historical hit establishes neither current simultaneous execution nor an ordinary-call price.


The [matched ordinary scheduler-call measurement](../../experiments/wk-whole-kernel/sched-call-cost/analysis.md) retains a clear syscall slowdown despite direct entry binding. Five KVM boots/80 entry-byte checks use two identical resident copies,native neighbors,reversed order and native-only shams. Uninstrumented compiled `sched_yield` phase medians266.869–270.759ns versus native116.666–122.886ns give+147.512..+150.852ns;shams span−0.865..+3.262ns. Separate counters witness256000 calls per compiled copy. These whole-syscall spans include the source body and checked native boundaries,not only the binding instruction. Complete switch-request walls1.319–130.257ms include transport/quiescence;without concurrent progress observations they are not a global pause bound. Preserve the slowdown,all native neighbors and the unaccepted PoC8 status rather than projecting direct linking into a near-zero measured overhead claim. Raw:`results/wk-sched-call-cost-20261017T175049Z/`;adjacent contrast,phase,switch and execution CSVs retain the evidence.


The [scheduler entry-switch progress measurement](../experiments/wk-whole-kernel/sched-switch-progress/analysis.md) adds actual concurrent syscall pairs to the existing request-wall observation. Five KVM boots retain65 entry-byte checks and0 worker errors;both workers exit/reap before graph retirement. All24 primary active worker/request cells and24 sham cells contain a complete numeric pair;phase labels or in-window completions alone receive no credit. Active request walls1.355–128.564ms coexist with a largest overlapping selected-worker call186.784µs,while a3.068ms call outside requests remains in the baseline. Zero dropped events makes the retained >2µs event set complete for these workers,not all CPUs or kernel execution. Full endpoints are retained;do not clip crossing gaps,subtract unrelated baselines,or equate long request walls with a machine-wide pause. The earlier per-task matrix still has185/192 unresolved selections on another image/route;the new global-entry observations do not causally repair it. Separate counters witness380692 compiled calls to the already linked root,with0 new names. Four reader controls catch endpoint/overflow overclaims. Raw:`results/wk-sched-switch-progress-20261017T182654Z/`;worker-window,baseline,load and execution CSVs retain the evidence. No ordinary-call price,changed-version benefit or PoC8 acceptance follows.


The [conditional-boundary entry replay/CSVs](../experiments/p-asm-files/native-conditional-20261017/analysis.md) observes109,365 compiled VMA calls,but optional fentry/fexit attachment changes the JIT prefix after the initial byte snapshot. Keep those witnesses separate from the byte baseline. A fresh observer-free arm retains all64 strict entry/JIT/restoration checks;native/compiled/failure workloads match. The observer’s automatic span output is not a native boundary-cost comparison.


RT's [two-application policy profile B](../../experiments/rt-live/policy-conflict/analysis.md#larger-record-profile-retain-the-failed-criterion-and-repair-the-harness) repeats the timer-resolution trap in the PoC8 continuity record above. Its `usleep(50)` start/completion polls produce median start waits3.889/3.861ms and completion waits1.291/1.828ms across two KVM replicas. A short functional mixed cell does not overlap,despite correct results and routed-call counts. Parent pair medians fail the declared benefit criterion,while secondary job intervals favor the mixed scan;neither may silently replace the other metric. Preserve both failed profiles and use explicit blocking start/completion messages for a fresh matched application run. Requested sleep intervals do not establish event resolution or concurrent execution. Raw:`results/rt-policy-conflict-20261017-01/profile-B-outputs.zip`;[wait extracts](../../experiments/rt-live/policy-conflict/data/profile-B-polling-overhead.csv). The blocking-pipe controller subsequently passes all full-size overlap/routing checks and reduces median gate waits to about86–130µs. Its ten-block pilot still fails the predeclared confidence rule,so medians alone receive no acceptance credit. A separately declared,fresh32-block confirmation passes all six comparisons with every sample retained;[confirmation and limitations](../../experiments/rt-live/policy-conflict/analysis.md#fresh-32-block-confirmation-passes-the-declared-catalogue).

The [priced SQLite agent-loop/CSVs](../experiments/eval/sqlite-agent-loop/analysis.md) shows a real6.7–7.7% scan-batch gain against native while rejecting both scan deployments. The predeclared32-block/75%-wins/256-remaining-batch rule gets21/32 and20/32 qualifying wins;projected credits0.672/0.544s do not repay7.992/8.986s qualification. Both indexed-query trials reject a22.9–25.0x native-relative regression. Allfour actual decisions execute the complete remaining work natively. Preserve the gross application gain,the stricter failed deployment criterion and the charged qualification work separately;do not enlarge the horizon after observing a failure. The512 actual selection/restore walls are calling-task API costs,not a global pause bound. Ten successful KVM guests,274752 query requests,864 diagnostic compiled hits and16 root retirements retain the evidence;source body verification still relies on the declared native mapping boundary rather than a closed all-eBPF allocator. Raw:`results/wk-sqlite-agent-20261017T231554Z/`.


The [matched accounting agent loop/CSVs](../../experiments/eval/accounting-agent-loop/analysis.md) separates recovering compiled overhead from improving native applications. An unchanged guarded-division recognizer changes the real root600→640 JIT bytes. Actual100000-getrusage benchmark jobs improve27.8–36.1% against unchanged compiled code,but remain1.08–2.53% slower than native neighbors. Full syscall cost falls from2.014–2.055×native to1.011–1.068×;unmodified BusyBox command jobs show no repeatable gain. Allfour fixed deployment decisions reject and all600 remaining pricing jobs stay native. Separate preflight counters record400608 application-window calls,zero inactive/native calls and zero recursion misses;they are excluded from timing. Eight real guests/984 checked jobs do not establish isolated binding cost or global pause. Prior EV compiled-relative accounting gains belong to their own image/compiler/cohort and are not native-relative or causal rerun evidence. Raw:results/wk-accounting-agent-20261018T013832Z/.


The [resident task-view reconciliation/CSVs](../history/wk-runs/wk-resident-task-views-20261018/analysis.md) catches two more omitted historical witnesses:the completed12-export memory view records258 compiled mseal calls,and the13-export file-effects view records133 dup3 calls. Both names are already linked,so the global name count stays2626 while its any-wave witness count rises196→198. The reader joins each binding to its actual admitted graph/target/unique observer slot and requires complete zero-live retirement in both observed/probe-free arms. It rejects a coupled slot substitution that would label mmap calls as mseal. Thirteen host methods pass;initial final-stage/Raw-label schema refusals remain under results/wk-open-image-20261017T055349Z/rt-resident-views-*.gz. Counter-only cells give no timings or blanket native-equivalence proof for placeholder/refusal controls. No new KVM execution or policy acceptance is inferred.

2026-10-18 WK crypto-loop recurrence: a full application counter window is
not the application's inner timing span. On the same task image the locked
negative stratum records12 predicate calls per job,while the unlocked client
records9238/9240. The locked jobs still allocate,change protection for checks,
fork and clean up outside their measured4096-pair loop. Keep these whole-job
counts as entry evidence,without relabeling them timed-loop hits or assigning
locked-mode timing changes to the merge policy. The [counted preflight and
CSVs](../../experiments/eval/crypto-agent-loop/analysis.md) retain both strata;
raw `results/wk-crypto-agent-20261018T022619Z/kvm/` contains the exact windows.

The same run retains standalone whole-page mprotect pair windows as controls:
application-wide counters cannot assign target hits to those separate windows.
Do not promote them to ordinary target-call or binding cost. Its two useful
unlocked decisions charge guest qualification only;617.5/795.7ms projected
credit exceeds587.4/370.5ms,but the1.175s source-processing and9.496s fixture
build costs remain separately visible. An actual keep is not evidence of
end-to-end cost recovery. The full [analysis and stage CSV](../experiments/eval/crypto-agent-loop/analysis.md)
records bothkeeps,locked rejections and actual future execution.

WK's14-export reconciliation retains RT's early-observer descriptor-retention
control as a diagnostic source,not another primary execution cohort. Its
inherited observer handles legitimately keep target IDs alive until worker
tables exit;the deferred/probe-free arms independently retire all24 graphs.
Use only the corresponding primary compiled counters for the one-name witness
union. The [source/readback and inflated-diagnostic control](../history/wk-runs/wk-resident-unshare-20261018/analysis.md)
recover three real unshare calls without another linked name or cost claim.

WK's15-export reconciliation found the next complete resident-view receipt
outside the previous family-name list. Discover a complete known table schema,
then validate its actual bindings/counters/retirement;do not require a code
edit for every new report title. The [personality readback](../history/wk-runs/wk-resident-personality-20261018/analysis.md)
retains266 direct task-field calls,0 new linked names and unmeasured timing.
“Raw output is” and “Raw:” are citation spellings,not different execution
contracts. All15 host methods pass;no compiler/verifier/runtime rule changes.

The [matched dup3 cost study](../experiments/eval/dup3-entry-costs/analysis.md)
keeps all byte-identical loaded copies and both treatment orders:pipe cases
span1.038–1.091×native,file cases1.061–1.731×. Forward copyB's99.57/115.61ns
file medians are not dropped even though other cases are close to native.
The p95 statistic is over8192-call window means,not individual-call tails.
Exact counter snapshots delimit the measured syscall loops;standalone global
pricing is cancelled when published roots remain after native restoration
and descriptor release. Task selection API walls remain separate from an
isolated pause or binding-cost claim.

The [October18 unchanged exit-cost study](../experiments/eval/exit-costs/analysis.md) retains a materially different native floor:BusyBox jobs are1.010–1.032× adjacent native windows in loaded guests,but1.266–1.270× a separate native-only guest. Raw fork/exit jobs also drift strongly across native-only phases. Two resource-only KVM controls observe controller RSS2588→26236kB anddata188→23372kB after cold loading. A nearby inactive-native contrast cancels this residency/history difference;it cannot establish default-native application overhead. Keep both baselines,copy/order contrasts andthe footprint data,anddo not attribute the gap to binding alone. Child-before-exit toparent-after-wait intervals include wakeup/reaping;they are not returning-call durations. All6 actual boots,12 primary root loads and14,260 jobs remain in `results/wk-exit-costs-20261018T064515Z/`;the adjacent CSVs retain the evidence.


The [exec-helper exit-cost follow-up](../experiments/eval/helper-exit-costs/analysis.md) directly exercises the cold-loader residency hypothesis: requester RSS stays2492kB/data188kB versus in-process26244–26248kB/data23372kB. Six successful KVM boots retain23,680 checked jobs and20 released root instances. BusyBox active/native-only ratios move1.249–1.447×→1.002–1.077×,but raw-job phase drift remains large; independent guests do not isolate binding overhead or establish a general near-native cost. Pipes plus Linux pidfd_getfd transfer actual manager/view descriptors without moving selection out of the caller. The first socketpair attempt stops before loading at rc30;errno was not recorded,so its cause remains unclassified. Preserve that failed boot and its original binary/archive,then check a distinct retry instead of replacing the receipt or changing the image configuration. API walls remain separate from pause and loader-placement gains from kernel-policy gains. Raw:`results/wk-helper-exit-costs-20261018T071434Z/`.


The [file-helper decision loop](../../experiments/eval/open-flags-agent/analysis.md) isolates a counter-window recurrence:build_open_flags has85 outer calls perBusyBox tar job,butonly69 between snapshots immediately outside its application timer. Sixteen validation opens occurafter timing. Four KVM boots/492 jobs preserve276 timed versus340 outer hits,andboth priced proposals reject(12.5%/28.9%slower thannative neighbors). Positive outer counters alone cannot establish timed engagement orspecialized-branch eligibility. Its first reader also assumes every host diagnostic haswall_ns;the actual site readback hasno timer. Keep that field blank,retain the initial KeyError anddo not invent a0ns cost. Source-global entry selection remains global,not per-process inner-function support. Raw:`results/wk-open-flags-agent-20261018T074124Z/`.


The [October18 cost-aware memory-policy trial](../experiments/eval/crypto-cost-aware/analysis.md) retains the earlier candidate,unmodified client and100-job horizon but charges measured controller/input setup,counted preflight shares,and all guest time through the decision. Actual unlocked application gains38.4%/36.2% yield only0.725/0.703s projected credit against11.754/11.254s known loop cost;all four proposals reject. A qualification-only shadow would keep only unlocked/reverse on these new timings,so charging costs changes one shadow decision. Do not describe the historical two keeps as this trial's counterfactual. The cost is a measured-loop lower bound,not irreducible deployment overhead:historical source/client/image preparation and current boot/transport are excluded. Same CLOCK_MONOTONIC_RAW durations are summed without subtracting absolute timestamps from different guests/hosts. Raw`results/wk-crypto-cost-aware-20261018T083725Z/`;all984 actual future/profile jobs andcharged terms remain in the adjacent CSVs.


The [shared named-interface measurement](../../experiments/eval/named-measure/analysis.md) reuses the actual resident link service and unchanged munmap body. Four KVM boots/240 real libsodium jobs separate complete application walls,32768-call invalid-munmap windows,and cold/warm command API walls under CLOCK_MONOTONIC_RAW. Probe-free paired syscall/application ratios are1.042/1.047;native-only phase drift retains1.116/1.013 application ratios. Warm link1.695ms andrestore47.135ms medians include IPC/journaling,not isolated kernel pause. Counted entries655380 establish execution in a separate arm,not a probe-free per-call price;655360 are the expected syscall controls and20 remaining entries only aggregate corroboration for crypto. The shared reader's copied-real-receipt controls refuse failed jobs,mixed clocks,inconsistent durations andentry mismatches. Raw`results/wk-named-measure-20261018T090210Z/`;this framework integration adds0 linked names anddoesnot complete PoC8.

The [RT per-request catalog step/CSVs](../../experiments/rt-live/named-refresh-analysis.md)
exposes duplicate counter readback when two loaded copies of one compiled name
share an aggregate map slot. Both KVM groups retain two mapping attachments but
emit that slot twice (four duplicate CPU keys per group). The cold observer now
keeps both attachments and records each labelled slot once:16 unique rows per
group,36 aggregate calls total. These include selected cold-controller calls;
they establish neither per-copy timing nor workload-only cost. Preserve failed
row summations separately from actual event counts and leave timings unavailable.
Raw archives: `results/rt-named-refresh-20261018-01/`.

The [October18 U witness readback](../history/wk-runs/wk-round-20261018T104000Z/u-named-witnesses.csv)
finds another collector omission:the checked named `live/functions.csv` has16
compiled __flush_tlb_all calls,20 pcpu_next_md_free_region calls and6
__kthread_bind_mask calls,butWK passed no observations from its U intake to the
shared union. The common named reader already checks those counts against
successful attachments,decoded real-entry targets,restoration and native-equal
workloads. Passing only these validated named observations recovers3 witnesses,
234→237,including one newly linked function;the linked total remains3,293.
Legacy cohorts without this count validation stay unmeasured. The22-method
ledger controls include an invented17-hit refusal and legacy exclusion.
The source remains `results/u-storage-types-20261018/`,not a new WK guest or
new cost sample;the round's compressed readback lives under the active census.

The [shared task measurement/CSVs](../../experiments/eval/framework-task-evolution/analysis.md)
turn aggregate engagement into a process-scoped check. The named service forks
selected jobs through its existing exec operation;the measurement client forks
an unselected peer. A removable PID map shares aggregate counters across loaded
copies,joins threads by TGID,andmustsum to the existing aggregate. All401,880
compiled mmap calls join80 selected jobs;native phases andpeers have0. Whole-job
counts include23 startup/validation calls around each10,000-pair timer,so do not
relabel them timed-only counts. Six new reader controls include wrong exec PIDs,
peer-thread hits,native hits,dropped counts andthread aggregation;a transport
control ensures refusal happens before pricing. The probe-free SQLite result
is2.0% slower internally/4.1% slower over complete exec/RPC walls andthe proposal
rejects. Global task-independent PID counters alone could not establish this
per-process result. Raw:`results/wk-framework-task-evolution-20261018T105901Z/`.

Its first workload build lacks the retained sqlite3.h. No setup clock origin was
persisted before that refusal;after the repair,it is impossible to recover the
full preparation wall from file timestamps. The resume therefore sums actual
recorded command durations,including the refusal,andlabels19.0s a lower bound
that excludes unrecorded intake/repair gaps. It doesnot recompile completed OS
units or invent a total. Future preparation persists its origin before work and
refuses resume after input consumption. The actual first refusal,header-only
repair,command clocks andcharged decision remain in that run andits cost CSV.


The [task-selected crypto trial](../../experiments/eval/framework-task-crypto/analysis.md)
loads a globally linked memory helper but receives task cold-link ENOENT before
any selected workload. Its separate native control completes 10,520 jobs;
that volume supplies no compiled speedup or task-execution credit. The actual
execution ELF contains the helper but no matching slot among 472 syscalls;
the pinned backend selects syscall-table exports only. Global entry support
and per-process selection have different domains. Preserve the exact refusal,
loaded-object versus named-own-body distinction, and the absent pricing arms;
a scope flag does not establish internal-helper routing or shared-state
compatibility. Raw `results/wk-framework-task-crypto-20261018T113312Z/` and
adjacent refusals/entry-scope CSVs retain this evidence.

The [shared task file study](../experiments/eval/framework-task-file/analysis.md)
retains a second concrete warning about faster-neighbor comparisons:its priced
proposal's complete tar jobs are7.37% worse,while native-only proposal-labelled
application intervals are1.050–1.178× the faster native labels andunchanged-labelled
intervals reach1.398×. The always-native peer also drifts. The conservative
keep/reject decision remains reproducible,but those phase/order effects cannot
be attributed to the guarded source transformation or binding. Its328,240 PID-joined
entries include six untimed descriptor controls per job;only two source-level
dup3 calls prepare each timed tar pipeline. Preserve whole-job engagement,
application timers andsteady syscall windows separately. Raw:
`results/wk-framework-task-file-20261018T122751Z/`,with adjacent application contrasts,
PID attribution anddecision CSVs.

The [resident task-cost run](../experiments/eval/framework-task-resident-cost/analysis.md)
prices the existing public rollback path instead of another catalog offer.
Each resident boot has one actual root load and12 selections of that same
checked candidate;the prior file-version protocol loads ten roots per resident
boot because every offered catalog is a fresh verification/materialization.
Its priced cold first-command204.742ms includes service initialization;
that wall andwarm32.501µs median are separate API/IPC/journal
measurements,not comparable labels for one switch operation or an isolated
pause. Candidate bindings andone-load count are checked in the reader;
multiple-version reuse refuses. Raw:`results/wk-framework-task-resident-cost-20261018T123622Z/`,
with adjacent load,binding andcommand-cost CSVs.

The [shared resident-version evolution/CSVs](../experiments/eval/framework-task-resident-evolution/analysis.md) distinguish offering a catalog from selecting an already checked candidate. A catalog re-offer causes a real load. The generic task service now exposes its existing verified candidate leases;five KVM boots retain two preflight bodies per resident service and check exact candidate numbers throughout. Warm view composition/selection still costs237µs API median,not an isolated pause or the single-view rollback's32.5µs. The15.9% adverse full-job decision and native-only drift remain visible;zero proposals are kept. Selecting retained versions does not itself establish application benefit or zero per-call overhead. Native restoration/noop cost rows also explicitly exclude fresh target loads.


The [RT user-address workload](../../experiments/rt-live/file-entry-20261018-02-analysis.md)
initially expects BusyBox printf to fail on /dev/full. Both initial native
workloads stop before publication;the exact host BusyBox also returns0 with
no stderr,while BusyBox dd returns1 and reports the failed write. Use the
latter error-reporting workload and rerun complete native/compiled pairs;
never treat that fixture correction as a compiler gain or omit the failed
native attempts. The final bounded workload equality and96 counted ordinary
calls do not supply per-call timings or exhaustive function differentials.

The [successful-file task measurement](../experiments/eval/task-file-success-costs/analysis.md) retains a protocol-selection recurrence:passing the global manager to the task service can pass BPF loading (179 instructions) yet refuse task-owner initialization before any selection. Keep that failed boot and restart the complete four-arm cohort with the task-view manager;do not reuse its preceding native arm as a matched price. The shared measurement frontend must honor the normal plan’s task_manager field in task scope while retaining manager for global/legacy plans. Seven host controls and a separate standard-plan KVM check pass,with8601 compiled calls/0peer hits;that diagnostic is outside the four priced arms. Six actual roots then receive172020 compiled calls and zero unselected-peer hits. Also keep the two valid timing aggregations separate:fsync phase medians564088ns versus566504/568243ns do not replace the actual1.032648 paired-faster-native median. Successful tmpfs readback is not disk durability,and the1.132407 whole record-job ratio shows no app speedup. A sibling/native-peer plan flag also does not establish overlapping inner work:actual intervals overlap only20/40 counted and28/40 priced active windows;retain the per-job clock/PID overlap extract and give no stronger concurrency credit.

The [October18 full-root closure readback](../history/wk-runs/wk-call-free-closures-20261018T1536Z/analysis.md) catches the opposite disassembly-extent error:LLVM --disassemble-symbols stops at an internal local LBB symbol,in_gate_area showing56 bytes instead of its152-byte STT_FUNC extent. Read section/start/size independently andbound ordinary disassembly to the whole extent. The separate reader reconstructs every byte for1490 actual loaded roots andrefuses the short initial view. Eight controls include a branch/local-label fixture andwide-immediate data,withno new kernel loads. Root-callee counts must use the full original function extent,excluding its load-only caller andalignment padding.

The [cold kernel-selection measurement](../../experiments/eval/task-select-timing/analysis.md)
separates 280 ns instrumented retained-view selection from its 51.306 µs API
wall and a separate 65 ns clock-pair control. The API includes observation-map
reads, IPC and journaling outside the kernel bracket; the bracket includes
timing overhead and is not a global pause. Keep the control unsubtracted and
use CLOCK_MONOTONIC consistently with bpf_ktime_get_ns, including workload
children. All 36 actual spans fit matching command windows; 20 archived
tables replay exactly, and the previous 18 RAW-clock tables remain unchanged.
Default manager instructions are byte-identical when observation is disabled.
The fresh image gives no causal comparison with the earlier API-only result,
and the 1.039946× record-job ratio provides no application benefit. Raw:
`results/wk-task-select-timing-20261018T2008Z/`.

The [October18 four-link source-gain run](../history/wk-runs/wk-current-closures-20261018T2032Z/analysis.md) has four actual links but initially fails every BusyBox workload because cksum is absent. Keep that two-guest pair;check the exact applet list andcompare complete sorted file contents in a fresh native/compiled pair. Five comparisons and20 entry-word checks pass,while all four entry counters remain0. Linked/native-restored coverage is established;function execution,per-function differential,price andapplication benefit remain unestablished. A corrected fixture is not an optimization gain.

The [October18 memory resource control](../../experiments/eval/agent-evolution-memory-20261018/resource-control/analysis.md) repeats the VMA-growth failure without lowering max_map_count:three readonly source versions admit andlink in KVM,butthe deliberately unbounded policy stops after65,518/65,658 protection pairs withENOMEM. Native,original andthe kept64-cap finish;allfive clients retain data andfree their region. Atfailure /proc/maps has65,531 lines withconfigured limit65,530;these counts are not equated tothe internal counter. The control demonstrates functional rejection after bytecode admission,not a memory-verifier denial. Cleanup precedes code restore,so generic state rollback isnot established. The primary35.817% crypto gain remains scoped toexplicitly unlocked buffers andglobal activation.

The [October19 VMA call-interface inspection](../../experiments/eval/agent-evolution-memory-20261018/cost-interfaces.csv) finds CONFIG_MODULES unset on the actual pricing image,and no exact private-predicate/caller entry in its selected native definition. Its raw kernel clock is declared. An external module harness and a direct declared-kfunc fixture therefore cannot supply the missing probe-free private-call price through those interfaces. Configuration/declaration inspection is not an attempted module load,a timing run,or proof that all measurement methods are impossible. Do not change the image configuration or add an unchecked call merely to fill a cost cell. Actual frozen inputs remain in the application study raw root.

The [October19 pipe policy control](../experiments/eval/agent-pipe-capacity/analysis.md)
measures104 actual BusyBox dd/cmp jobs in two native KVM boots. Ordinary
userspace requests for1MiB rather than64KiB improve paired pipeline times
8.006%/8.185%;this is a native tuning result,not a live replacement benefit.
The linked round_pipe_size helper is inlined in the actual native pipe_fcntl
path. Its two admitted replacement bodies therefore cannot establish proposal
execution on that path. Real caller composition is required and retains its
mutex argument rejection. Both native tuning and compiled execution must be
measured before attributing application benefit to kernel replacement.

The [October19 cold-switch trace](../../experiments/eval/entry-switch-trace/analysis.md)
finds that trace_clock=mono changes graph-event timestamps but not the pretty
function-graph duration's trace_clock_local() source. Leaf formatting also
collapses the return record. Two actual parent durations disagree with mono
endpoint deltas by3,885/2,766ns;the reader refuses that reconstruction. Decode
separate original ring-buffer entry/return records with public libtraceevent,
then pair the same task/depth using only mono timestamps. Forty real switching
windows retain all160 CPU stopper spans andzero lost events. Their common
3.5–3.9µs median residence has a1.052ms tail andisnot an uninstrumented IRQ-off
orwhole text-patch pause;complete API walls remain milliseconds. Seven full
workload boots/700 real crypto jobs preserve35.543% priced paired benefit,
while native-only adverse controls remain visible. Twelve host reader/clock
controls and21-table packed-output replay pass. Global restore/noop scope text
also must not claim a fresh catalog load;this label repair changes no timing.

The [October19 cold kfunc follow-up/CSVs](../experiments/eval/entry-switch-kfunc/analysis.md) keeps publication(1.37–1.69ms),restoration(83.38–109.24ms),native no-op(240/430ns) andAPI walls separate. Forty command-associated spans plus2 shutdown no-ops come from actual optional manager clocks;no clock-control subtraction. Restore/native-noop API mixtures cannot stand infor an all-restore population. The kfunc includes drains anddescheduling;neither it norAPIwall is a global pause. Do not subtract prior boots' stopper medians to fabricate a drain price. A separate untimed arm still gains35.668% on600 total real-library jobs;this adds0 links oragent decisions. Raw: `results/wk-entry-switch-kfunc-20261019T023516Z/`.

The October19 [immutable scalar-field batch](../archive/experiments/u-imports/write-once-final-20261019/analysis.md) compacts40 lookups in24 of26 roots,including1,286→12 submitted instructions for inat_get_opcode_attribute. All104 scoped roots retain50 complete admissions;42 prior objects/authority tables are identical. Five already-admitted names newly link through the shared interface,but this is no new body admission or field invariant. A five-name replay checks96 ordinary uprobe events across native/compiled windows,yet every replacement counter stays0. The inspected native insn_get_prefixes body directly reads the table without calling the selected out-of-line entries. These receipts establish linked entries and shorter code,not their execution,per-call speed or full caller replacement. The separate33-name run observes14 allocator calls and two set_cpu_online calls;those witnesses do not transfer to the five new entries.

The [October19 retained global-version study](../experiments/eval/global-resident-versions/analysis.md) finds that the old service ignored explicit candidate numbers: a real request for1 kept2 while reporting success. Compare acknowledged bindings with the requested version, not only active names or transition history. The shared global service and transaction reader now enforce that request; actual malformed/unknown requests retain the prior binding and rollback passes. Actual target loads10→2 and warm API37.328→1.421ms distinguish retained selection from catalog re-offer; unchanged manager bytes and actual loaded-body receipts keep this separate from ordinary-call cost. Application gain37.366% in the retained boot does not causally explain its difference from36.781% in another placed-code boot. Raw: `results/wk-global-resident-20261019T030441Z/`.

The October19 [plain raw citation reconciliation](../../experiments/wk-whole-kernel/linked-coverage/plain-raw-citations.md) finds that editorial backticks were accidentally required before otherwise valid checked U cohorts entered the union. Accept the explicit quoted orplain results path without relaxing any entry/admission/restoration/workload checks. The actual receipt replay recovers six linked names andone historical witness,with0 new KVM/compiler calls;all28 host regressions pass. A recount isreporting recovery,not a new compilation orexecution gain.

The October19 [published-prefix comparator](../experiments/wk-whole-kernel/open-image/wk-open-image-20261019T033119Z/delta/analysis.md) catches actual host-reporting pitfalls before publication:the common CSV helper uses an unsuffixed name below1MB andomits an empty table unless given its schema. Resolve the emitted part andretain an explicit empty advancement header. Read a growing prefix's tables andmetadata underthe existing publication lock:the first fixed64-row diagnostic ran after128 rows were published,not after64 regressions. Initial source/failure andqualified readback are compressed;13 watcher and5 comparison controls pass,withno new compiler/KVM calls from the reader.

The October19 [automatic scalar-storage batch](../archive/experiments/u-imports/automatic-storage-20261019/analysis.md) adds two complete admissions and links one of them. Its other new link was already admitted. The separate two-name replay restores both entries and samples0 calls for each;28 allocator calls belong to a prior body. Report the3,558→3,560 scoped union separately from source admission,execution and cost. The native pair has86 registered interfaces;its27→29 absolute loads cannot be compared with a larger native catalog as a compiler regression or gain.

The [October 19 GNU tar/grep loop](../../experiments/eval/agent-atime-20261019/analysis.md) charges preparation repairs instead of reporting only the successful compiler command. Its initial diagnostic did not retain a monotonic start, so the cost is explicitly the measured wall from the first resume plus recorded earlier command walls, not complete bootstrap wall. Missing frozen Python dependencies, omitted retargeting, discarded root debug attachment and an unoptimized forward-declaration helper all preceded application pricing; those receipts stay separate from verifier stops and benefit. The frozen-source dependency rule remains in [complete compiler snapshots](../../docs/dev/lessons/frozen-compiler-header-layout.md); the instrumentation failure remains in [native entry retargeting](native-instrumentation-on-bpf-target.md). The policy intentionally defers atime like native noatime; application gains must retain that native policy control and cannot be described as metadata-equivalent or novel to live replacement.

The [October19 concurrent credential-service repeat](../../experiments/rt-live/groups-service-fresh-20261019-01-analysis.md)
repairs a stale-output validation weakness: a buffer containing the previous
good group list could hide a missing/partial copy even when every returned
value was compared. Poison every response before the syscall, retain the
earlier exact source/run separately, and repeat both native and compiled
pairs. All98,304 new requests pass; the earlier roughly6.7% latency gain is
not confirmed. Keep request/IPC costs and joint completion separate from
per-call binding costs; shared immutable state and positive version counters
do not establish conflicting best policies or a mixed-assignment benefit.

The [conversion-inline follow-up](../../experiments/rt-live/groups-inline-20261019-01-analysis.md)
then inspects actual code: the forced helper is not an identity, because it
checks invalid GIDs andreads overflowgid. Inlining retains that logic and
removes4,097 dynamic helper calls per successful query;the callback grows
702→783 bytes. Two cost pairs show14–21% shorter paired-service requests,
including with a different scalar peer active,but no mixed win over uniform
paired. Keep duplicate observed evidence counted once andall native outliers;
static call removal alone does not establish a general speed guarantee.
The [declared2:1 service workload](../../experiments/rt-live/groups-aggregate-20261019-01-analysis.md)
then measures whole-batch completion rather than assuming a faster client
improves the joint result. Six distinct KVM boots pass221,184 requests, but
mixed ratios0.613/0.858/0.839/1.737 retain an adverse tail despite a0.849 median.
A native-restored sham also reaches2.150;its cause is uninstrumented andcannot
be subtracted. Keep all windows andthe equal-volume regression, count reused
observation evidence once, andleave reliable joint/conflicting-policy benefit
unaccepted.

The [October19 retired-citation repair](../archive/experiments/u-imports/entry-citation-20261019/analysis.md) finds the same editorial-label dependency after cleanup: “Raw output was under” withheld seven otherwise checked links. Accept that explicit quoted orplain run citation while retaining every activation,decoded-target,rollback andworkload check. Paired receipt-only readback restores3559→3566 andscheduler296→297;28 controls pass,with no new compiler orKVM execution. This restores earlier credit rather than adding seven more links.

The [October19 kept-policy transfer](../../experiments/eval/agent-applications-20261019/analysis.md) reuses identical memory policy/unchanged objects across three other real library clients: unlocked keyed BLAKE2b gains36.173–38.830% complete-job wall (48/48 wins across three probe-free loaded copies),but Ed25519 signatures0.892%,public-key mailboxes1.126% andall default-locked cases miss5%. A gain in a protection-heavy client does not transfer to a computation-heavy orlocked population. Preserve these negative controls alongside the positive agent result;reusing its kept candidate isnot another source proposal/keep decision ornew linked name. Six actual KVM boots/3,600 jobs and14 packed-output replay tables retain the evidence;three observed code placements do not establish universal timing robustness.

The [October19 matched mprotect cost](../experiments/eval/mprotect-path-cost-20261019/analysis.md) separates real source-containing syscall work from binding cost:three probe-free original/native medians are1.068–1.177× unlocked,whilethe actual counted arm is1.460×. A priced-only reader excludes evenan inflated counted ratio andrequires actual root entries (29 controls pass). The no-change path hasonly3 lifetime helper hits versus8,259–8,261 onchanging paths;do not price those asone helper invocation persyscall orsubtract across boots. A fully locked three-page microbench canbenefit fromdeferred joins whiledefault-locked secret-buffer applications do not:their guard/locking layouts andVMA work differ. Keep that syscall improvement separate from application gain,source equivalence andthe still unmeasured isolated binding price. Six KVM/1,800 jobs/14,745,600 timed syscalls and14 packed-table replays retain the evidence.

The [October19 packaged minisign transfer/CSVs](../experiments/eval/minisign-transfer-20261019/analysis.md) runs the unchanged distribution binary with normal unencrypted-key options and no library locking override. All four application-batch medians remain negative in three probe-free copies (0.209–3.282% slower); none of 192 matched pairs gains 5%. The counted run confirms 33 actual compiled target entries per signing process and 8 per verifier process, including loader/startup/exit. Engagement alone does not establish the frequent protection pattern or 35.817% benefit of the earlier unlocked library client. Separate ordinary application windows from harness validation, API cost and binding-only cost; keep the packaged negative alongside the bounded positive. Six KVM boots, 12,000 timed commands, 12,000 output checks, 2,400 tamper refusals and 16 packed-table replays retain the evidence; no new source proposal or keep decision is claimed.

The same packaged study's [bounded deployment follow-up](../experiments/eval/minisign-transfer-20261019/deployment/analysis.md) first attaches the real observer but omits `RT_MEASURE_OBSERVED=1`, which labels an instrumented agent decision. The common reader refuses rather than treating the counted arm as priced. Retain both original pilots and charge their measured guest rounds; rerun with the existing explicit flag without relabeling records or weakening the reader. The final priced decision rejects (−4.365%, 0/16 wins, 77.930 s measured-cost lower bound versus zero credit) and executes all 256 future jobs natively; the separate counted control observes zero compiled entries in its 256 future jobs. Reusing a successful source proposal is an application-deployment trial, not another source target or a new keep.

The [October19 batched accounting application round/CSVs](../../experiments/eval/accounting-bulk-agent-20261019/analysis.md) exposes a single-version assumption in the common per-task counter reader. The actual current controller offers distinct execution versions1/2 with observation slots0/16;the old reader refuses the genuine second version after one successful5,520-job KVM. Join explicit preflight version bindings to each selected TGID instead of assuming version1. Wrong/unknown versions,native/sibling hits andlost counts still refuse;31 measurement tests pass. Older binding replies omit version identity:all5,520 legacy rows and852,280 calls remain unchanged in a real archived readback,without claiming independent per-version observation for that old protocol. The original reader refusal andboth reader sources remain raw;no guest rerun,verifier relaxation ornew linked name follows from the parser repair.

That batched accounting round then completes six KVM boots with 33,120 primary and 33,120 native sibling jobs. Across three probe-free copies the ordinary syscall loop improves to0.422–0.438× native, but full controlled BusyBox jobs do not meet acceptance (−17.854–−29.938% gain,2/48 qualifying wins each);all15,000 future primary jobs stay native. Keep the RPC/fork/exec/stdout/wait job scope explicit:it does not isolate an application-main duration or establish a causal algorithm regression. Faster ordinary calls do not establish an application keep. The real source version is reused,so neither another source target nor authoring-cost amortization is credited. All63,120 exact outputs and1,597,440 checked syscalls retain this boundary.

The [October19 lowercase-citation recurrence](../history/wk-runs/wk-raw-citation-casefold-20261019/analysis.md) replays the old andnew parser against actual checked cohorts:3597→3599 links,+2/−0,U pgprot2cachemode/valid_phys_addr_range. The committed citation already names raw compiler/KVM outputs;requiring capital Raw wrongly withheld it. Descriptive raw labels are case-insensitive whileactual activation/current-image/byte/rollback/workload checks remain mandatory. All29 controls pass;no compiler/KVM/new admission orwitness claim.


The October19 [RT residency policy case](../../experiments/rt-live/residency-policy-20261019-01-analysis.md)
keeps another negative uniform control: four mixed windows take73.632–86.972ms,
while the best retained uniform is67.706ms. Real pagemap/PFN/UNEVICTABLE and
VmLck checks distinguish eager and deferred policies on one shared file, but
correct residency and sparse-worker gains do not establish an eager advantage
for the dense worker or a mixed-policy win. The shared-memory fault-around
path already populates neighboring PTEs;128 observed sparse PTEs after eight
reads invalidate a one-fault-per-page assumption. All20 uniform windows,
including a357.699ms outlier, remain. The declared32/256 job volumes are not
retuned after measurement. The common comparison helper retains every
chronological equal-volume control; native policy flags are explicit, so matching
outputs are not promoted to unchanged-argument resource equivalence or
independent compiled allocator algorithms. No per-call binding price is inferred.

The [October19 long credential-service control](../../experiments/eval/accounting-service-agent-20261019/analysis.md) completes5504 selected/native-peer jobs with77 reused root PIDs. End-of-boot PID-only counters refuse even though10504 processes pass2689024 response and178568 compatibility checks;do not treat those collapsed counts aslifetimes. A generic serial-exec interval records CPU/PID counter deltas before work andafter both owned trees drain. Legacy ambiguity,wrongeven-version/native/sibling hits andcounter loss still refuse;40 host controls pass. Actual map info thenhas empty names despiteELF names;the shared loader exports actual counter-map IDs andthe client reads only those IDs. A short KVM passes7 intervals/1536 compiled calls. The full primary control thenpasses5504 intervals across76 recycled root PIDs:28,224 root calls perversion,zero native/sibling root calls,withall28,656 EOF calls perversion reconciled tothe intervals (432 non-root calls areseparate). Allfailed/control walls arecharged,no verifier/kernel/observer orbudget changes. [PID](../../experiments/eval/accounting-service-agent-20261019/pid-reuse-control.csv) and[map controls](../../experiments/eval/accounting-service-agent-20261019/map-identity-controls.csv) retain evidence. The [packaged-interpreter transfer](../../experiments/eval/accounting-python-agent-20261019/analysis.md) recurs when its new measurement client borrows the older controller executable: rc5 before any job, despite both source-derived loads succeeding. Rebuild the matching retained controller with the already landed map-ID exporter before continuing; retain and charge the failed host round and rebuild. An up-to-date reader cannot add metadata to an old producer binary.

The [credential-service native control](../../experiments/eval/accounting-service-agent-20261019/analysis.md) also catches a stronger concurrency claim:future job4375 has a3,188,300ns gap between its two valid inner service intervals despite both roles passing the shared rendezvous. A barrier before work cannot guarantee later overlap under scheduling. The first reader assertion refuses thecombined report;its failures remain compressed. Preserve every pair,record actual signed overlap/gap andmark the every-inner-window criterion unaccepted;do not drop the sample,claim universal concurrency orchange the fixed gain/payback policy. [Overlap census](../../experiments/eval/accounting-service-agent-20261019/overlap-summary.csv) keeps qualification/future cases separate. No guest,source-object,kernel orbudget change isneeded.

## Fork-tree source calls and conflicting policies, October 19

[RT's COW/hash study](../../experiments/rt-live/cow-policy-20261019-01-analysis.md)
exposes a root-only observation limit: ordinary selected calls in forked job
children were excluded from the shared task reader. Optional kernel-observed
parent edges now join one cooperative exec tree to its checked capabilities;
1,918 actual compiled calls include1,904 individually joined timed jobs. Missing,
conflicting/cyclic ancestry and multiple exec lifetimes earn no descendant
credit;old root-only counts remain unchanged.

Conflicting per-job rankings still do not establish joint usefulness. Eager
locking helps writer medians while deferred helps queries;at the fixed16:256
volume,mixed357.652ms loses to a retained uniform330.687ms window. All windows,
job tails and all three priced copies remain. The default observer is removable;
its parent reads/atomics are not ordinary binding cost. Native do_mlock owns
allocation/COW/locking here,so this is not two independent compiled allocator
algorithms or unchanged-hint resource equivalence.

The convenience launcher mislabeled two runs;captured plans showed observer-free
full workloads. They remain in prices instead of being discarded. A run label
cannot establish observation mode or workload volume;the actual shared plan
and output do. The common runtime already takes that explicit plan.

The [RT session-ownership follow-up](../../experiments/rt-live/session-ownership-20261019-01-analysis.md)
finds that the task reader scoped observer attachments by session but looked up
workload roots by PID alone. A host mutation of retained KVM receipts moved
48 actual root calls from session 0 to session 1 and the old reader accepted
them. Scope both root lookup and count collection by `(session, PID)`;
missing parent edges in one session cannot borrow another session's ancestry.
Identical numbers in independent receipts remain distinct, while reused roots
within one session still refuse without lifetime evidence. The new two-session
KVM control observes 28 calls per session and passes separate native comparisons;
it neither demonstrates real PID recycling nor reopens the closed policy prices.


The [RT threaded SQLite continuation](../../experiments/rt-live/sqlite-threads-20261019-01-analysis.md)
finds a second attribution mismatch: the observer records TID/TGID counters
and TGID parent edges, while the shared task reader follows TID ancestry and
requires TID==TGID. The real KVM run succeeds but the old report silently
discards452 worker-thread calls and credits only18 setup calls. Resolve process
ownership from the kernel-observed TGID in that session, preserving each TID
and its offered-version check. The same completed pair then credits470 calls;
unknown groups, missing/conflicting parents and cross-session/version claims
still refuse. Native sibling leaders share the selected workers’ mm but receive
no compiled hits. This is calling-task selection, not process-wide sibling
replacement; it adds no component-call routing or new linked name.


## RQ2 register values, IRQ pairing and helper work, October 19

The [266-name timing study](../../experiments/eval/overhead/scale-analysis.md)
first compared entire machine registers for narrow C values and void returns.
Mask the observer's logical values to native BTF widths and ignore void return
bits; this does not license changing the compiler's physical register effects.
The first corrected pilot retains 667 samples across four real KVM boots.

A task/interrupt-context key then loses irq_enter_rcu returns because the
function itself changes interrupt nesting. A per-task LIFO observation stack
pairs all 744 native and 732 compiled pilot calls; overflow remains a reported
lost observation, never a source execution bound. Source context-switch and
migration distinctions remain explicit. The expanded protocol retains 210850
samples with real recursion losses; none of its missing names receives zero
cost or completion credit.

Coarse pointer classes also overstate apparent compiler gaps. push_rt_tasks
has 120.6-517.81x ratios in two observed copies, yet a separate same-clock
parent/helper diagnostic sees one-helper-call medians of 130ns in both forms.
Calls making two to four helper invocations can spend tens/hundreds of
microseconds in that real native helper; a 201205ns native outlier also has
149974ns outside its helper interval. Retain the work mixture and unexplained
time instead of assigning the entire gap to 11-to-35 root instructions or
subtracting tracing as a production binding price. The diagnostic has 1522
records and 96 native-equal workload windows, with no observer recursion loss.
Historical protocols are not pooled into a favorable headline. The complete
then-145/266 coverage table keeps unmeasured contexts, entries and input states open.

The [task-context extension](../../experiments/eval/overhead/scale-task-analysis.md)
captures the actual first five syscall words from BTF-resolved pt_regs fields
before its body timestamp. Eight KVM boots pass120 workload windows and retain
38304 samples across21 functions, moving the common-class union to166/266.
Whole-request windows remain distinct: rounded fsync body medians30/30ns
coexist with ordinary 256-call window additions0.799/0.822ns per request.
setgid's whole-request ratio reverses2.241→0.961 across repeats despite the
same static root size and100/100ns fixture body medians. Keep both copies,
user-loop/entry/exit work and unmatched mutable kernel state explicit rather
than subtracting these different brackets into a binding price. The newly
refused legal-NULL wrapper remains an unpriced native functional control.

The [two-root continuation](../experiments/eval/overhead/scale-arrivals-boundary/analysis.md)
retains24 actual parent/helper records from96 checked KVM windows. Its first
summary grouped different roots together by child-call count; include the root
function in that grouping key. proc_tgid_stat and vmstat_cpu_down_prep have
different helper work and cannot share one median merely because both call a
helper once. Root-specific residuals reverse between copies, and a128393ns
native formatter outlier spends126643ns inside its helper while a44001ns
compiled CPU-offline outlier spends42411ns outside the observed cancellation
helper. Keep both observed causes and unexplained delays; neither a small root
nor subtracting its traced helper establishes a production binding price.

The [RT writable SQLite continuation](../../experiments/rt-live/mutable-cli-20261019-01-analysis.md) repeats the FILE_LOCKING-disabled native prerequisite failure. The [shared source registry/CSV](../archive/experiments/rt-linking/shared-source-registry-20261024/analysis.md) repeats it: flock refuses before publication on the same small image. A standard process-shared robust mutex uses existing futex support; the kernel and its configuration remain unchanged, and a host control checks owner-death recovery. Do not carry the earlier immutable/unix-none recipe into a concurrent writer claim. A coherent native base enables ordinary FILE_LOCKING and the shared builder refreshes both source variants against its image;old instruction bindings correctly refuse. Actual pending sleep syscalls replace an unreliable wchan-name assertion. The final bounded mutable-inode pair passes,but the earlier immutable policy benefit does not price it. SQL transaction undo and code-view rollback remain separate primitives;Linux retains the mutable algorithms. Ten boots include all failed prerequisites/observations and native-only/source controls.

The [RT hot-journal extension](../../experiments/rt-live/crash-cli-20261019-01-analysis.md) observes a valid synchronized journal while the table-root page still matches its original bytes. That page may remain dirty in SQLite's cache while overflow pages spill. Require actual changed payload bytes before claiming recovery of spilled state; the passing continuation samples an overflow page and compares the entire recovered payload. Keep the four failed-observation boots, native SQLite undo and runtime code rollback separate.

The [RT resource-journal continuation](../../experiments/rt-live/effect-cli-20261019-01-analysis.md) adds explicit private fd/map inverses before code-view restoration. Its two actual failed restoration requests occur after cleanup;fresh transport recovery leaves deliberately reused fd numbers open. This is bounded handle/mapping rollback in native cold bootstrap code,not an admitted runtime body or inversion of shared writes. The native baseline marks56 transport-only rows unexercised rather than presenting them as completed native checks;the immutable policy prices remain separate.

The [RT partial-inverse continuation](../../experiments/rt-live/inverse-cli-20261019-01-analysis.md) observes real ENOMEM when undoing a middle mapping of a merged VMA under temporary guest VMA pressure. One later-created alias is already removed;the remaining alias/fd and both code leases stay live. The trial view remains known(published1),unlike an unacknowledged code-restoration request. Repair plus abort retry preserves the deliberately reused address and native neighbors;premature transport recovery refuses EBUSY while inverse records remain. Native Linux reaches the same resource refusal. This extends private resource cleanup evidence without establishing shared-write inversion or a new runtime admission.


The [RQ2 no-fault observer counterexample](../experiments/eval/overhead/scale-nofault/analysis.md)
shows why an observer must avoid the function it is measuring. No-fault reads of
task-switch counters recursively invoke the observed predicate; entry-probe
suppression leaves the separate return probe active, producing 3,108 misses,
1,554 unmatched returns per observed arm and zero usable spans despite passing
workloads. Reading those fields directly through the verifier's typed current-task
pointer restores pairing; eight matched KVM boots retain 4,896 samples with no
losses. Numerically used physical address-word formals require their full bits in input
joins: NULL-state matching erases values observed by numeric address predicates.
The unused second source formal has an incidental native register value, so
the workload establishes its fixed helper request independently. Generated JIT
memory guards can remain when source-IR check counts are zero; inspect actual
machine code before attributing code growth or assigning a cost per check.

The [October19 RT controller-unlink reader](../../experiments/rt-live/memory-retirement-20261019-01-analysis.md) initially compared all322 observer calls with306 workload-only PID calls and failed readback. Sixteen controller setup calls belong to the excluded PID set. Compare cumulative snapshots with the full per-CPU export, then keep workload/excluded totals separate; use an explicit idle boundary for phase deltas. The corrected209-call post-history-drain delta receives no timing credit. The failed reader is retained;no guest reruns or new identity gate. Raw: `results/rt-memory-retirement-20261019-01/`.

The [October19 argument-role follow-up](../experiments/eval/overhead/input-argument-roles/analysis.md)
finds the converse measurement trap: umount_check transports an unused formal
and a memory-only pointer through integer registers, so comparing both full
words suppresses all common classes. The same object/authority now matches
when both original and prepared IR establish the actual roles; native code
confirms the unused first register and one memory read. Numerical address
predicates still retain full bits. Eighteen counterexample controls and four
KVM boots/48 checked windows pass. Pointer contents remain unmatched, and
neither rounded equality nor the coarser pointer class proves a universal
compiler tax. The pilot's older descriptive method sentence is retained beside
its actual role/configuration tables; the main metadata states the new policy.

2026-10-19 default-harness recurrence: making the existing SQLite scan/index
counts configurable changes the default host binary text by16 bytes, even
though the requested counts remain8/100. The initial byte-identity assertion
fails. [Actual binary shapes and separate native compatibility control](../experiments/eval/sqlite-scan-heavy-agent-20261019/analysis.md)
retain the failure and functional evidence. Do not describe a source refactor
as byte-identical preservation or infer performance from that assertion. The
actual kernel candidate objects remain unchanged; the new32/100 population
is a separate cohort, and neither verifier semantics nor price criteria change.

The auxiliary default-control wrapper also rejects its JSON image string at
the Path-based guest API before GuestProcess starts. Its compressed traceback
and zero-KVM refusal remain in the same study; converting the argument does
not justify counting a guest for the failed host attempt.

The [record-argument observation repair](../experiments/eval/overhead/register-word-observation/analysis.md) catches a measurement error after the existing INTEGER-record ABI admits tnum_step on the newer image. Two C formals occupy three integer argument registers. Counting formals drops the final scalar word and joins different calls. Reuse the existing checked ABI classifier for observation positions; the old reader fails the two-word-record host control, while five corrected controls and a separate native/compiled four-KVM pilot pass with all three words retained. A named source parameter count is not the machine argument-word count; this repair grants no entry permission or pointer fact.


The [October19 shared-memory filesystem timings/CSVs](../experiments/eval/overhead/scale-shmem/analysis.md) distinguish medians of equally weighted input classes from call-sample medians. Sparse creates of controller output logs receive as much class weight as repeated workload creates:the aggregate reads1980→3465/2040→2610ns while mode0600 file classes read310→320/320→320ns and exclusive classes300→320/310→435ns. Preserve both views,actual sample counts and input/window groups. Root growth5→21 instructions,three NULL checks and a native call instead of a tail jump establish code changes;they do not assign all aggregate time to those changes. A separate nested-probe run reads410ns parents/320ns helpers in both forms,with additional probe effects and different windows. Workload ratio reversals and pointer-NULL-only matching limit causal claims even with one clock,correct workloads and real entries.

The [October19 scan-heavy SQLite first price](../experiments/eval/sqlite-scan-heavy-agent-20261019/first-price/analysis.md) makes a native-baseline scope explicit:8.142% isagainst matched native-policy cells within the replacement-enabled guest. Its separate native-only Linux guest supplies five same-native sham medians;all five give5.442–6.905% descriptive cross-boot benefit,kept separate fromthe matched estimate andthe original conservative decision gates. The actual version/arm columns and[all baseline medians](../experiments/eval/sqlite-scan-heavy-agent-20261019/first-price/separate-native-baselines.csv) retain this distinction. Both quality gates pass,but2434.292s charge exceeds119.271s projected credit;all10000 future pairs run natively. A native-policy label alone doesnot identify a native-only boot orisolated binding price;no guest,gate orhorizon changes follow.


The [October19 broader-catalog comparison/CSVs](../experiments/eval/overhead/scale-catalog/analysis.md) finds four active syscall-wrapper bindings with zero entry calls in both observed forms,despite3840 checked timed requests and192 warmups per wrapper per main boot. Native dispatch calls the underlying helpers directly after inlining the wrappers. Neither live bindings nor successful syscall results establish execution of that named replacement. Keep these requests unpriced,and leave event-count cells empty when probes were disabled. The same profile adds four genuine completion/TTY body comparisons;native peer unlock inlines work that generated code sends through the separately linked tty_unlock entry,so a smaller root can cost more. A separate existing personality entry records1368 calls per form andproves the shared actual-BTF argument-frame decoder;11 host signature and14 report controls pass.

The [October20 writable shared-view test](../experiments/rt-live/shared-write-views-20261020/analysis.md) checks CPU stability inside every sample but initially pins only priced samples. Its untimed native warm-up returns the correct SQLite rows and exits its CLI successfully, then rejects because the parent moves from CPU 1 to CPU 0. Pinning before warm-up preserves the migration check and gives six successful final native/compiled boots. Both complete 32-block comparisons remain: the first crosses parity and the second favors mixed views, so this writable-sharing workload has no repeatable benefit claim. Earlier incomplete pairs and all their completed compiled timing blocks remain in the CSV/raw rather than being discarded. Raw `results/rt-shared-write-views-20261020-01/`. The [October24 selector study](../experiments/rt-live/learned-process-policies-20261024/analysis.md) repeats the missing initial-affinity condition in the base client: two workers exit before readiness, with no exact old CPU predicate captured. Pin before warm-up while retaining the check; record actual CLI child PIDs for entry attribution. Preserve the completed pre-repair negative price and both final mixed-sign prices separately.

The October 22 [RT balanced-publication cut](../experiments/rt-live/balanced-native-batch-publication-20261022/analysis.md) ([CSV](../experiments/rt-live/balanced-native-batch-publication-20261022/results.csv)) exceeds the observer’s 64 counter slots: 60 attachments return ENOSPC despite nine successful functional comparisons. Keep that initial evidence and give unattached versions no execution credit. Count-only observation now uses additional unchanged-size maps with separate bank/slot labels; global observers detach after checked replacement and reattach before reuse, retaining cumulative maps. The repaired KVM pair reconciles all 124 labels with PID counts and observes all nine hot versions. Reused maps need not emit another map-metadata row: validate actual map IDs and cumulative label counts rather than assuming one metadata row per attachment. Individual map sizes and verifier budgets remain unchanged. The [live-snapshot continuation](../experiments/rt-live/live-counter-snapshot-batch-process-20261022/analysis.md) also clarifies attribution after unlink: zero counts with detached watches describe retained counter state. Entry readback and the separate native differential check native behavior in that interval.

The [RT file-open cost/CSV](../archive/experiments/rt-linking/file-open-costs-20261024/analysis.md) finds 5.7–5.9 µs added per short-lived file cycle because last close frees the operations table and the next open repeats kallsyms lookup. Resolving the immutable native address at view publication leaves 63–109 ns median added whole-cycle cost in this run. The same module and workload remain; retain every counterbalanced round and price open/calls/close together, rather than dividing that difference into a claimed callback instruction cost. The address adds eight logical bytes per changed function, not another code body.

The [October27 V cold-transport timing/CSVs](../../experiments/v-linking/mapped-control-20261027/analysis.md) compare two mapped-header and two map-syscall F1 runs in B/A/A/B order on the same image and fixed entry set. Median readback intervals are 119.739 versus 1.463 seconds and complete controller intervals 136.417 versus 19.831 seconds; all four samples remain recorded. Those intervals include diagnostic work and continuous integrity pressure on a loaded host. Logical copy counts are API payload accounting, not measured DRAM traffic; different background round counts are not throughput samples. The improvement does not measure replacement-function call cost or admit another function, and the fast mode remains opt-in. Both transport flags still refuse the protected native route.

The [October27 V expanded-context execution/CSVs](../../experiments/v-linking/context-execution-20261027/analysis.md) retains both visits to one generation instead of overwriting its first trace and increases the stock per-CPU buffer while adding real userspace operations. Distinct retained source-body entries rise from 879 to 1,014, with 137 new and two previous bodies absent. Workload, retention, capacity and scheduling all change, so this is no single-cause coverage gain. Stock counters expose 913,718 retained of 2,164,198 written records. Map exact providers to own versus containing source bodies, report absent evidence separately, and keep all-body invocation unproven; these observations add no admission or call-cost measurement.

The [October27 V process-tree trace comparison/CSVs](../../experiments/v-linking/foreground-trace-20261027/analysis.md) keeps the workload, native image, binaries and trace capacity fixed while selecting stock `set_ftrace_pid`/`function-fork`. Overwritten records fall from 1,176,530 to 105,560, yet distinct retained source bodies fall from 1,010 to 951 because tracing excludes other tasks and idle contexts. Raw controls and background/idle PID observations expose the scope difference. Retention and breadth are separate properties; a narrower trace is no compiler/binding loss or source-coverage gain, and neither mode proves invocation of every prepared function. Keep all-task tracing as the default and report both samples and their union.

The [October 28 fast-export receipt audit and CSVs](../experiments/wk/wk-export-receipts-20261028/analysis.md) distinguish real console traffic from the older reader’s host compatibility stream. Census wave 9 guest 2 has an 873.724-second guest lifetime, but its 18,367,536-byte experiments exports through QMP in 2.564727 seconds. The actual console is 12,984 bytes; a file named serial.log expands to 24,503,093 bytes because the host appends legacy experiments framing after the memory read. That marked host stream is not UART traffic and cannot price serial transport. All eighteen saved archives match their actual receipts, with no serial experiments frame on the wire. Three copied raw-directory citations are corrected from October 27 to October 28 without a guest or verifier rerun. Boot, verifier work and log packing remain unseparated inside the guest lifetime.
