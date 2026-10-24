# An adapter or fixture failure was not an application result

A differential runner can fail because of packaging, permissions, parsing or the oracle itself. Agreement of two incomplete or wrong streams is not proof of correct Linux behavior.

## What happened

In the 2026-07-29 log, [233688d1](https://github.com/eunomia-bpf/ebpfos/commit/233688d1) repairs the Spindle workload oracle, [6fae06d0](https://github.com/eunomia-bpf/ebpfos/commit/6fae06d0) repairs the source-task pytest adapter, and [3e4e35ba](https://github.com/eunomia-bpf/ebpfos/commit/3e4e35ba) accounts for readdir buffer retries. [The phase record](../history/2026-06-to-09-phases.md) limits reviewed workflow claims. The later [differential README](../history/toolchain-before-end-state/difftest/README.md) compares complete byte streams; [M2 history](../history/2026-10-10-m2-busybox-set-rounds.md) records controls rejecting identical but incorrect states and a BusyBox executable-mode loss before source execution.

The native-route era supplies specific negative controls: [78f18d0b](https://github.com/eunomia-bpf/ebpfos/commit/78f18d0b), 2026-10-02, caught a dummy-net adapter losing the `set_mac` commit; [0dd1d230](https://github.com/eunomia-bpf/ebpfos/commit/0dd1d230), 2026-10-04, rejected a truncated expected BusyBox-output prefix in real KVM. The [differential STATUS](../history/toolchain-before-end-state/difftest/STATUS.md) also says a block test falling back from absent `/dev/ram0` to a plain host file is diagnostic only. Each observation establishes the named control's scope; agreeing partial output or substituting a different device cannot establish the intended full source behavior. These checks catch observed oracle mistakes and add no component admission requirement.

Earlier external workload and pathname-policy fixture cases are summarized in [historical workload reproduction](historical-workload-oracles.md), with their [previous detailed evidence](https://github.com/eunomia-bpf/ebpfos/blob/4505a83a/docs/lessons/workload-oracle-boundaries.md). The compiler and KVM adapter failures below retain their separate executed scope; sharing an oracle error or observing a selected path does not establish the intended source behavior.

On 2026-10-03 [16cb0a35](https://github.com/eunomia-bpf/ebpfos/commit/16cb0a35) records that the guest console did not identify its adapter, so native-versus-native could satisfy a component claim; persisting the host verdict accompanied regenerated char/dummy/veth KVM comparisons. [d01fe9c9](https://github.com/eunomia-bpf/ebpfos/commit/d01fe9c9) separately caught driver checks proving only that inputs existed and a KVM script was invoked, without establishing the selected adapter or trace kind. [2f8cbf26](https://github.com/eunomia-bpf/ebpfos/commit/2f8cbf26) negative-tested a char provider that loaded but recorded a native fallback, and [c237b3de](https://github.com/eunomia-bpf/ebpfos/commit/c237b3de) stopped a later fallback batch escaping first-match parsing. [The differential STATUS](../history/toolchain-before-end-state/difftest/STATUS.md) retains the bounded three-seed source comparisons, including `results/omp-live-{char,dummy,veth}-20261004/` and their `-s99-`/`-s1234-` siblings; its later removal of per-run provenance bindings is explicit.

These repairs establish what the oracle actually compared and executed. A script-text check is inexpensive but cannot prove the selected compiled body ran; complete runtime observations and an independent native result cost fixture work and are stronger evidence. Today's all-eBPF design uses native Linux separately and does not restore route fallback counters or native stubs. Expected output equality still needs engagement with the actual compiled source and complete ordered effects; none of these controls establishes product speed or general source equivalence. The [forked page-lock probe/CSV](../../experiments/rt-live/forked-locked-views-20261020/analysis.md) also removed a report assertion that treated reader-PID totals as reader-plus-descendant totals: count children separately using their observed UID and selected version; the initial report-only failure remains in raw output.

## Root cause

Inference: setup success, parseable output or mutual equality was sometimes insufficient to establish the intended oracle’s behavior. The cited repairs are distinct failures, not one assumed root cause.

## Options and trade-offs

Comparing returns alone is cheap but misses partial writes and stream loss. Independent expected-state checks and complete ordered output cost fixture effort and catch observed oracle bugs. Native Linux run separately supplies the semantic baseline, while exact input and error scope preserve P4. Tests remain bounded evidence and cannot prove all source paths; timing belongs to a separate measurement.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) require real KVM and a separate native differential oracle.

## Notice it early

Check that each side executed the intended body and all observations are present. Include controls where both streams share the same error.

## Related lessons

[multivariate input sampling](multivariate-input-sampling.md), [guest output attribution](interleaved-serial-records.md), [source less admissions](source-less-admissions.md), [performance attribution](performance-attribution.md).

## A byte-difference reference disagreed with Linux strncmp, 2026-10-12

The first [signed-callee run](../../experiments/proto/archive/loops/continuation-signed-result/README.md)
expected unsigned byte subtraction as the complete `strncmp` result. The
inspected Linux source and canonical IR instead choose only -1/0/1. Original
and observed native code agree on all 2,579 inputs, while the fixture reference
fails 2,548; the runner stops before any BPF guest. This is a measured reference
error, not a compiler failure. Correcting the independent reference to the
source's comparison and rerunning fresh native/BPF guests preserves every
native result, ordered read and call tuple; every BPF function body is unchanged.

Both attempts and the failed reference rows remain compressed/extracted:
`results/proto-continuation-signed-result-20261012-{01,02}/`. The original
native function remains the full-value baseline; a string comparison's sign
convention does not specify a byte-difference magnitude. Final negative
compiler controls separately expose 2,558 wrong signed widenings through
full-width observations. The source returns only -1/0/1 here; these finite
inputs are not evidence for every libc or kernel implementation.

## Native-phase application fault before compiled selection (October17)

The [WK natural-application baseline](../../experiments/eval/task-applications/analysis.md) passes90 jobs in its native boot, then the resident-copy boot records a BusyBox `sort` user segfault and a failed pipeline while both groups are still selected to native code. The failed span ends before either first compiled selection. Its underlying cause remains unknown; do not call it a compiler rejection or use the later successful cells to price the failed boot. The parent abort also leaves one job and target-release receipts incomplete. [Actual failure](../../experiments/eval/task-applications/failures.csv),[all saved jobs](../../experiments/eval/task-applications/jobs.csv); raw `results/wk-task-applications-20261017T211819Z/kvm/`. All20 real graph loads admitted, but no counted boot ran. Stop this baseline, retain the failure and withhold matched cost and execution claims rather than retrying until successful.

The [RT sysfs batch/CSV](../../experiments/rt-live/name-match-batches-20261020/analysis.md) initially assumed a 256-byte pathname component must fail with ENAMETOOLONG. Separate native Linux instead returns ENOENT for missing kernfs names up to 4,095 bytes; the 4,096-byte pathname reaches the VFS length refusal. The corrected workload keeps the original native failure and checks both boundaries. A name limit from another filesystem is not a sysfs oracle.

The [RT session-change control/CSV](../../experiments/rt-live/detached-views-20261020/analysis.md) initially rejected an inherited session ID of zero before its child workload ran. This L1 guest actually starts in session zero. Accepting the nonnegative old ID preserves the distinct check that a successful `setsid()` child becomes a new session and process-group leader with its own PID. The initial native warm-up failure remains separate from the six completed comparison boots. The later [PID-query batch/CSV](../../experiments/rt-live/pid-query-batches-20261021/analysis.md) repeated this trap for both inherited process-group and session IDs: its first native boot failed the positive-ID fixture check before compiled admission. Both IDs are nonnegative; only successful creation of a new session/group must return the new leader PID. The failed boot and corrected fresh pair remain separate.

The [RT newly shared file control/CSV](../../experiments/rt-live/transferred-file-views-20261020/analysis.md) first stopped before participants when its socket-pair setup returned application status 230 in both guests. The earlier [shared-memory control](../../experiments/rt-live/shared-mm/analysis.md) already records that this L1 disables the socket syscall with ENOSYS; ordinary Linux syscall availability cannot be assumed for this cohort. Preserve those failed boots and state the executed transport: the revised workload publishes a new file through a group-writable directory, then removes its permissions and name while both processes retain descriptors and mappings. It establishes no socket transfer result.

The [RT map type batch/CSV](../../experiments/rt-live/map-type-batches-20261020/analysis.md) retains two more native fixture assumptions: this L1 has tracepoint programs but rejects socket-filter program loading with EINVAL, and program arrays accept BTF metadata because their operations table has no reject callback. Performance-event arrays explicitly use `map_check_no_btf` and return ENOTSUPP (524). The corrected cases preserve the earlier native failures. Its object-name candidate separately reaches a real verifier refusal for an unbounded pointer offset; passing native name outputs after refusal does not establish compiled-body execution or authorize replacing the missing pointer bounds with a cast.

The [RT directory initializer batch/CSV](../../experiments/rt-live/offset-initializer-batches-20261020/analysis.md) first stopped in native Linux at status 21 because the fixture assumed newly created names would follow a saved directory position. Libfs uses the offset map to locate a starting dentry, then follows sibling links; new entries can precede that cursor. Check the surviving old tail after deletion and all new names after rewind, and retain the failed native boot. Published initializer names with zero entry counts, including the [scheduler intake/CSV](../../experiments/rt-live/scheduler-walk-batches-20261020/analysis.md), establish admission and publication/rollback only; neither directory output equality nor a source caller that refuses its native pointer-argument contract establishes compiled-body execution.

The [RT deletion batch/CSV](../../experiments/rt-live/map-delete-batches-20261020/analysis.md) initially stopped in native Linux at status 12 because its C driver checked libbpf failures against raw syscall `-1`. The linked libbpf helper returns negative errno through `libbpf_err_errno`; check `-EINVAL`/`-ENOENT` and errno consistently, and retain the failed native boot. This fixture correction changes no kernel deletion behavior. The [mixed admission probe/CSV](../../experiments/rt-live/mixed-admission-batches-20261020/analysis.md) also first compiled its arena client against stale host UAPI headers lacking `BPF_MAP_TYPE_ARENA`; selecting the retained image's UAPI headers fixes the host build without changing the kernel or substituting a map type. The [Bloom allocation probe/CSV](../../experiments/rt-live/filter-allocation-batches-20261020/analysis.md) initially returned `EINVAL` with host headers: Clang left the `bpf_attr` union tail unspecified, and the newer kernel interprets some of those bytes as map-create fields. Use the retained image UAPI and zero the complete syscall argument buffer before individual member stores; aggregate union initialization alone does not establish wire padding. The repaired driver also runs with host headers as a KVM regression. The [operations-table/iterator batch](../../experiments/rt-live/map-validation-batches-20261020/analysis.md) preserves three further native client failures: an unknown operations type reports Linux ENOTSUPP (524), descriptor zero may name an existing non-BTF file, and named syscall events are absent when FTRACE_SYSCALLS is disabled. Use an explicit invalid descriptor for EBADF and the available raw syscall tracepoint; neither repair changes kernel admission or verifier rules.

The [locked-growth report](../../experiments/rt-live/grown-locked-views-20261020/analysis.md) initially mistook a generic `initial-receipt-observed` directory for the older session-ID failure fixture. Naming the new archived failure `inherited-limit-receipt-observed` preserves both evidence sets and restores the complete report without weakening either check; the failed host report is retained separately.

The [October21 RT VT message batch](../../experiments/rt-live/vt-message-batches-20261021/analysis.md) first fails only in native Linux: KDFONTOP GET treats width/height as input capacities even with a NULL font-data pointer, so zero initialization returns ENOSPC. Supplying valid capacities repairs the fixture; fresh native/compiled guests then match seven complete outputs and observe 384 readiness/128 discipline calls. Retain the initial native failure separately from verifier and publication results; no compiled body changes.

The October21 [RT directory/folio batch/CSV](../../experiments/rt-live/empty-directory-batches-20261021/analysis.md) first fails in native Linux at madvise with ENOSYS: this L1 disables CONFIG_ADVISE_SYSCALLS. No compiled guest starts. The corrected workload explicitly checks that the refused advice preserves mapped bytes, then unmaps and remaps the shared file to check retained page-cache data. Its final native/compiled pair also checks forked writes, alias mappings and truncate/extend. Retain the original native boot without final-case or BPF-call credit; adding a syscall-availability assumption to an oracle is not a component failure.

The October22 [time-conversion runtime test](../../experiments/rt-live/time-conversion-source-batches-20261022/analysis.md) initially required a positive round-robin interval for SCHED_OTHER. Separate native Linux rejects that fixture: its fair scheduler returns zero on an idle runqueue. Keep the failed native boot and accept nonnegative, normalized intervals; do not change the compiled body or verifier to satisfy an invented oracle condition. The corrected native/compiled pair and actual timestamp-entry counts remain separate in the CSV.
