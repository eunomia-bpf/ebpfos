# Bind accounting dispatch to its accepted operation

RT reproduces an operation-ownership bug in separate native/eBPF KVM: seven
delayed entries carrying old acceptance tokens claim the new requests at their
recycled record indices. The new compiled `arrival_begin_bound` operation
validates the original token and reserves the versioned pending execution
segment while claiming that operation under one writer. All seven stale
entries now refuse with their current record, execution slot and source-call
count unchanged. The proper entries still complete all 24 accepted requests.

Previously, the compiled entry reserved a segment and then read the record's
current acceptance before claiming it. The primitive token check was correct,
but the caller supplied the replacement token rather than the token from its
own accepted request. Each delayed entry returned success after two source
calls on the new request; its rightful entry returned `EALREADY`. Total source
calls remained 336 and values matched native. Those observations alone did
not detect who consumed the operation. Both counterexample controllers finish
with 21 failed checks, and neither run is reported as successful ownership.

The product API takes five arguments, including a typed immutable entry
description containing acceptance and context kind. It checks closed admission,
the accepted identity and waiting state before mutating either operation or
execution record. The private reservation helper is shared with existing
entry operations, preserving slot overflow and busy refusal. A successful
transaction records a pending segment and a distinct writer claimant token;
the entry retains that token and its protected segment incarnation through
source execution and completion. Ordinary source calls do not use this policy.
The owner supplies stable, nonoverlapping inventory/record/binding storage,
valid context, executable references and complete membership. The API supplies
none of those missing kernel-wide integrations.

Raw evidence is `results/rt-busybox-dispatch-20261012-01/` through `-04/`:

- `01`: original dispatch behavior, both real guests reproduce seven wrong
  operations. Full state/dispatch tables match across native/eBPF despite the
  expected ownership failures.
- `02`: native repaired behavior passes. The compiled load returns ENOSPC
  with exactly 33,554,431 worker-log bytes, ending at 491,900 processed
  instructions. Named successes and that count are not executable admission.
- `03`: the identical complete BPF object admits with compact worker logging.
  The controller also captures the acceptance before starting its thread,
  avoiding reads of the parent's mutable observation copy. All seven stale
  entries refuse and the complete differential passes.
- `04`: ordinary `--arrivals` now selects the repaired entry by default.
  Its complete BPF object is byte-identical to `02`/`03`; the previous arrival,
  rollback, removal, reactivation and delayed-completion workload passes again.

Sources, compiler records, preprocessed declarations, IR, objects, commands,
serial output, verifier logs and complete guest tables are retained compressed.
The seven-stage LLVM 18.1.3 pipeline compiles the C runtime and entries to
eBPF; C++/libbpf only prepares and drives this test. Original Linux/native
runtime code executes only in the separate oracle guest. Both guests use KVM,
four CPUs, 1 GiB and the in-place Linux 7.1.8 L1 image
`.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage`, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
The fixed worker/manager process 491,900/4,701 instructions under the unchanged
one-million limit. The worker's complete compact log is 184 bytes. It proves
the load result and total work, not individual named-global attribution or a
restored instruction trace. The earlier verbose failed log remains separate.

[Results](vm-dispatch-results.csv), [delayed-entry controls](vm-dispatch-controls.csv),
[source states](vm-dispatch-observations.csv), [operation records](vm-dispatch-records.csv),
[export states](vm-dispatch-exports.csv), [timings](vm-dispatch-timings.csv) and
[attempts](vm-dispatch-attempts.csv) preserve the comparison. The fixed guests
match 208 source states, 203 arrival states, 65 export states and seven delayed
entry controls. Eight actual task holds and 28 stale completion refusals still
pass; both guests execute 336 source calls. The default regression matches
208/196/65 states with the same source-call count. All seven source-import
controls repeat in every build.

Release through partial export abort and retry to publication has fixed-run
medians 84,486 ns native and 107,570 ns compiled across eight trials. These
include controller calls and thread joins and exclude the later dispatch
controls/delivery. They are not an isolated cost or general latency bound.
Both original accounting provider objects are byte-identical to the previous
arrival step: no runtime instruction or lookup is added to their source calls.
Entry overhead is not separately timed.

BusyBox again generates 128 requests through actual verified file work;
each targeted workload trace observes 6,538 native accounting calls. Objects
remain private and **zero live kernel functions are replaced**. No kernel,
KOperation, declared-native registration, verifier rule, budget or whole-image
batch changes. Live syscall routing, source registration discovery, full
context/reference integration, layout migration and code retirement remain
open. This repairs dispatch ownership for the known stable scalar-request
inventory; it does not claim the 80% BusyBox replacement target.
