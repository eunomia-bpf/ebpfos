# An additional BusyBox-path component loads and switches as compiled code

The exported Linux `set_normalized_timespec64` now runs through the component
loader and whole-call switching policy in separate native/eBPF KVM guests.
Both complete time-component pairs and the fresh accounting regression pass:
six guests, 56 comparisons. Each time guest performs 144 original normalization
calls, including eight actual held old calls and eight completed new-version
updates before old-code retirement. Final state is seconds -4 and nanoseconds
999999999. Live BusyBox replacement remains unverified.

## Why this component

WK `wk-20261013T140427Z` records this original function compiled, independently
admitted and closure-complete. Its source table row is 6180: no ordinary callees,
no indirect calls and two empty assembly constraints in the normalization loops.
It is among the 60 closed members of the 1,012-function canonical BusyBox trace.
[Selection](time-component-selection.csv) retains the actual verdict. The Linux
export is in `kernel/kernel/time/time.c`; timekeeping and time arithmetic call
it to normalize seconds and nanoseconds. It updates both fields of a live
`timespec64` supplied by its caller. The 16-byte record contains no pointers,
which permits later generated migration without first solving pointer rebasing.
It performs no source registration, timer arming or work submission.

This extends runtime application to another admitted BusyBox-path member rather
than changing a compiler rule for an unadmitted body. The admitted source and
small scalar state make it independent of the remaining tree, allocator and
indirect-call failures. The initial runtime groups and their measurements remain
unchanged. Grouping grants no extra field authority or layout compatibility.

## Original source and independently loaded versions

The compiled provider starts from the retained WK unit
`results/wk-20261013T184705Z/units/6180.bc.gz`. Its actual prepared Linux body
already folds the empty assembly-constrained loops to arithmetic; RT does not
handwrite the function or change the source operation. The original native
oracle is separately selected by `llvm-extract-18` from the canonical native
`linked-ir.bc`, preserving the original loops and empty assembly constraints.
Only this one function is extracted; the canonical IR stays in place. Native
and compiled input hashes and complete compiler identities are retained in
[context](time-component-context.csv). The source bodies, IR, emitted objects
and commands remain in compressed raw.

Version two applies ordinary LLVM O3 optimization to the prepared source.
Both versions have the same operation and layout. Each object contains one
syscall test entry, the original source member as a directly called subprogram
and the diagnostic hold callback. It shares one actual owned-state map across
all nine loaded instances, along with stable pause storage. ELF/BTF preparation
uses the libbpf C API; compiled C issues the actual program load and retains its
file descriptor and nonreused successful-load handle.

The linker checks symbol, callable BTF prototype and every type version in the
entry's contract, including its owned `timespec64` and pause storage. An altered
owned-type contract is refused before publication; restoring the actual contract
permits selection. Both versions' real BTF contracts are in
[contracts](time-component-contracts.csv). No native implementation is called
as a replacement fallback in the compiled guest. No new KOperation, declared
native-set member, L1 change, verifier analysis or budget is introduced.

## Whole calls and retained state

An independent compiled C owner uses the existing program-reference,
execution-inventory, drain and linking functions. For each of eight switches,
a real old invocation normalizes its input and then holds before returning its
entry result. The candidate prepares while it remains active. Closing admission
makes a new entry return `EAGAIN`; drain, publication and retirement return
`EBUSY`. Only after the actual old invocation returns and completes its execution
ticket does a fresh scan permit the new version to publish.

Each old entry and exit marker identifies the same implementation. Publication
retains the whole completed 16-byte object. The new implementation then performs
another normalization before the old program closes; its completed result also
survives retirement. The source calls remain direct, with no switching lookup
or metadata operation in the normalization function. Entry tracking occurs at
the supplied test entry boundary. Final drain and current removal close the
ninth descriptor and remove the binding; the bootstrap owner itself stays fixed.

The test supplies its complete two-slot execution inventory. Final timed trials
place the held workers explicitly on CPUs 0 through 3, twice each, in four-vCPU
KVM. This is private object/entry coverage, not discovery of all real Linux
callers, IRQ/NMI frames, aliases, by-value containers or future producers.

## Attempts, actual KVM and comparisons

| Raw root under `results/` | What ran | Result |
|---|---|---|
| `rt-time-component-20261013-01` | Full Linux time translation-unit native build with retained generated headers | Host failure on namespace fields/fentry configuration; no KVM |
| `rt-time-component-20261013-02` | Exact canonical native function and prepared compiled source | Host link failure: ambiguous `timespec64` BTF; no KVM |
| `rt-time-component-20261013-03` | Repaired source types, held switches and post-publication work | Both guests pass |
| `rt-time-component-20261013-04` | Same workflow with ordinary-call timing and explicit worker CPU placement | Both guests pass |
| `rt-time-component-accounting-regression-20261013-01` | Preceding accounting owner-ledger/inverse workflow | Both guests pass |

The full translation unit was unnecessary for a source function with no
ordinary callees. Its namespace-header inconsistency was not isolated; the
actual diagnostics are retained rather than classified as verifier failures.
Canonical function extraction avoids changing unrelated headers or source.
The second failure came from the fixture declaring `tv_sec` as plain `long long`
while the source retained the `time64_t`/`__s64` chain. Physical fields matched
at source import, but emitted BTF contained two published versions of the same
record. The fixture now uses those actual source typedefs. The ordinary ELF
linker check is unchanged. The recurrence is recorded in the existing
[synthetic-entry lesson](../../archive/lessons/synthetic-entry-memory.md).

All guests use four virtual CPUs and 1 GiB memory, with the in-place L1 image
`.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage`, SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`. It reports
Linux 7.1.8 #6 SMP PREEMPT, built by Clang/LLD 18.1.3. LLVM 18.1.3 uses the
retained project pipeline. The time component admits with 141 instruction slots,
three function records and 1,572 verifier-processed instructions; the owner
processes 1,434. Every actual load retains its own log. The limit remains
1,000,000. [Metadata](time-component-programs.csv) and
[verifier extract](time-component-verifier.csv) retain real program identities.

Each time guest records nine loads/closes/publications, eight held calls,
41 expected contract/lifetime refusals and zero unexpected failures. Its 144
source calls comprise 128 BusyBox-generated requests, eight old held calls and
eight new-version updates. All nanoseconds lie in 0..999999999; complete inputs,
results and owned fields match native Linux. There are 26 complete ownership
observations and eight held-state observations.

[The extractor](extract_time.py) passes eight fresh full native/eBPF time streams,
four complete first/final histories, five unchanged executable-section controls
and 39 fresh accounting streams equal to both the native arm and preceding
retained baseline: 56 comparisons. The accounting regression still completes
153 inputs/354 Linux calls, including the preceding inverse recovery. All 13
CSVs are below 1 MB; the largest is 31,593 bytes. See
[cases](time-component-cases.csv), [ownership](time-component-ownership.csv),
[held state](time-component-held.csv) and [comparisons](time-component-differential.csv).

## Measured cost and remaining work

| Final median, microseconds | Native | Compiled |
|---|---:|---:|
| Prepare/load candidate, including verifier logging | 54403.611 | 54708.057 |
| Publish the already-drained replacement | 23.380 | 6.470 |
| Retire detached old descriptor | 96.370 | 80.822 |
| Ordinary normalization entry call | 21.080 | 1.495 |

[Timings](time-component-timings.csv) retain every observation. Ordinary timing
covers only the entry call, excluding entry bookkeeping and owned-state reads;
compiled timing includes BPF test-run transport. Native timing includes its
wrapper/clock/scheduling effects. Publication and retirement include transport
and owner-state observation. These finite observations do not isolate source
instruction cost or establish a causal performance ranking. The unchanged
executables between the two time pairs show that timing and CPU placement add
no compiled switching operations.

The native kernel trace records 3,355 and 3,511 calls to
`set_normalized_timespec64` during the final native/compiled workloads respectively;
the earlier pair records 3,451 and 3,335. [Trace extract](time-component-trace.csv)
retains those separate kernel calls. They confirm actual activity of the
selected export in this workload; they are not calls routed through our
replaceable component.

This adds one privately exercised original BusyBox-path function to the existing
allocator and accounting members. It adds zero WK admissions and zero live
replaced BusyBox-path functions; the 80% live-replacement goal remains open.
No owned layout changes in this run. Generated migration and inverse for this
record, complete live caller/type-user closure, real entry publication and
physical reclamation remain subsequent work. The original function has no
source effects to ledger; the runtime's existing registration tests remain
separate evidence. No whole-image batch runs here.

All raw output is retained compressed under the five cited roots. Failed expanded
work is removed only after byte verification of its archive and publication of
this analysis and extracts. Canonical IR, BTF and image are reused in place.
