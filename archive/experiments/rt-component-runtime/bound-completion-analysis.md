# Finish an input and its execution reservation together

The allocator component now completes its accepted input and releases its
execution reservation in one compiled writer operation. Separate native and
eBPF KVM guests preserve both records on all eight mismatched-slot requests,
refuse all 168 pending-entry completions and finish 168 inputs/336 original
Linux calls. Eight pairs of concurrent finishers each produce one success and
one `-EALREADY`, without another source call. Actual manager replacement also
passes on the new completion path. Live BusyBox binding remains open.

## Why the old sequence was insufficient

The chosen source remains admitted Linux `pcpu_block_update`: two entries per
object, four supplied CPU-local records, generated 32/40-byte migration and the
existing effect journal. The [execution-ticket repair](slot-tokens-analysis.md)
made different slots' reservations distinguishable. It did not make two
separate completion operations a transaction.

`results/rt-completion-pair-unsafe-20261013-02/` demonstrates that distinction
in both guests. Two actual source entries retain old pointers. The first source
call returns; the second remains held. The diagnostic completes input one with
its valid claimant, then attempts to release slot two with that claimant.
Releasing the mismatched slot returns `-ESTALE`, but the input has already
become done. Both reservations remain held. Thus the composed request reports
failure after changing one of its two records. Individual primitives enforce
their own contracts; their composition cannot promise an unchanged pair.

The diagnostic does not repeat the completed algorithm, publish, migrate or
retire the affected graph. It releases and joins the second actual call before
intentional controller exit 12; workload cleanup exits 143. These exits describe
a counterexample, not completed workload execution.

## Product operation and caller contract

New product C `ebpfos_arrival_complete_bound` acquires the same inventory writer
as claims and publication. It checks the retained claimant against both the
input and execution ticket, requires a claimed input and an executing segment,
and validates the segment's live version/kind. Only then does it mark the input
done and clear the execution holder and version. Duplicate completion of the
same finished pair returns `-EALREADY`; mismatched tickets return `-ESTALE`.
Pending or saved entries refuse completion. Failed requests change neither
record, although a writer refusal that acquired the writer advances its sequence.

The entry-set allocator uses this operation by default in arrival modes. Its
caller no longer performs a separate execution release. Unbound input completion
remains available for its original independently managed owners. The negative
diagnostic explicitly retains the two-operation composition.

This is one writer interval, not a hardware atomic multiword store. Other
writers and validated inventory scans observe the completed transition through
the existing writer protocol. Unsynchronized raw reads are not promised a
transactional snapshot. Inventory/slot/input association, disjoint storage and
allocation lifetime remain entry-owner obligations.

The source entry must already have returned its terminal result. The caller
retains that result and retries only completion after a writer refusal; it must
not replay the source effect. This helper does not discover source frames or
prove that a caller reports return correctly. Both pointers and public data
layouts remain unchanged. No kernel, verifier, native-set or KOperation changes.

## Execution and replacement

Successful pair: `results/rt-bound-completion-20261013-01/`. Both controller and
BusyBox workload exits are zero. Complete before/after records show every
successful finish changes only input state to done and execution holder/version
to zero, retaining arguments, operation, claimant and reservation ticket.

| Observation per primary guest | Count |
|---|---:|
| Successful complete input/execution pairs | 168 |
| Mismatched-slot / pending-entry refusals | 8 / 168 |
| Concurrent finisher pairs / success / already-done | 8 / 8 / 8 |
| Original Linux calls | 336 |
| Held source pairs / crossed-ticket refusals | 8 / 16 |
| Concurrent claim pairs / producer pairs | 8 / 8 |
| Source loads / closes / rejected second entries | 26 / 26 / 8 |
| Layout publications / cancellations / inverse refusals | 9 / 8 / 4 |
| Residual registration targets / unexpected failures | 0 / 0 |

All 21 complete differential streams match: nineteen byte-for-byte, with only
the preceding producer acceptance-ticket projection on inputs and operations.
Completion tickets and execution bytes are not projected. Extraction checks
every complete pair and both actual replies in each finisher race. Both full
unprojected input histories remain committed.

Fresh regression: `results/rt-bound-completion-runtime-20261013-01/` uses the
new completion operation while actually replacing the allocator manager. Both
guests complete 160 inputs/320 original calls, nine manager loads/closes, eight
replacements, four held manager calls and four saved successful continuations.
Each guest refuses eight mismatched completion pairs and 160 pending finishes.
All nineteen complete differential streams match byte-for-byte.

Forty baseline comparisons retain the Linux outputs, CPU matrices and counts:
ten streams per guest against `results/rt-slot-tokens-20261013-01/`, and ten
regression streams per guest against `results/rt-slot-runtime-regression-20261013-01/`.
Writer sequence values and transaction bytes change when the separate release
is removed and pending-finish controls are added. Those old opaque histories
are not claimed equal. New full histories are compared with the separate native
oracle. The extract contains **656 complete finish records** across both pairs
and both execution modes, plus every mismatched request and finisher reply.

## Admission and first rejection

`results/rt-completion-pair-unsafe-20261013-01/` reproduces the native partial
completion, but its compiled manager rejects before any source execution.
After the first call, a reloaded slot selector has no inherited bounds:
`R2 unbounded memory access`, invalid arguments to `ebpfos_execution_change`,
**1,673 processed instructions** under the 1,000,000 limit. Controller exit is
4 and workload cleanup 143. The earlier source check does not constrain that
later load.

The corrected C boundary captures the checked slot pointer before the mutating
call. Run 02 admits and executes the complete counterexample in both guests.
No range mask, substitute argument, verifier rule or budget change is used.
The existing scalar-range lesson records this recurrence. Both attempts keep
their exact source snapshots, verifier logs and guest output.

The repaired manager processes **10,511 instructions**; replacement variants
process **11,762/11,763**, and the unchanged independent handover **1,404**,
under unchanged limits. The 156 admission rows cover both new successful pairs.
Original provider and full source component objects remain byte-identical;
manager code changes for the new completion operation. No original-function
admission gain is claimed.

All guests use the retained L1 Linux 7.1.8 #6 SMP PREEMPT image, Clang/LLD
18.1.3, four CPUs and 1 GiB. Image SHA256:
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
The project LLVM pipeline compiles runtime C; the C++ boundary uses libbpf's C
API. The image, canonical IR/BTF and library are read in place. No whole-image
batch runs in this workstream.

Primary native/compiled traces record 8,056/8,446 Linux allocator calls, including
4,656/5,003 BusyBox calls, with no recorded `LOST`. Those kernel workload calls
are separate from the 336 private component calls. WK now reports 53/1,012
BusyBox-path functions admitted with closure. General caller/holder discovery,
source registration idiom integration and live BusyBox entry binding remain
open; this step adds no executed BusyBox replacement share.

## Timings and retained extracts

| Phase | Native median | Compiled median | Samples |
|---|---:|---:|---:|
| Source layout publication | 0.855 us | 3.926 us | 8 |
| Source closed interval through publication | 745.290 us | 1.080439 ms | 8 |
| Accepted ordinary source entry | 150.938 us | 230.9835 us | 128 |
| Regression manager publication | 1.425 us | 6.6105 us | 8 |

These separately booted guests share a host. Ordinary timing includes transport,
CPU pinning, input/reservation checks, map reads and CSV writes. It does not
establish bare Linux-call cost or zero overhead. The unchanged direct source
objects contain no new switch lookup or accounting. Concurrent completion is
counted, not separately timed; no cross-run speedup is attributed to the change.

`bound-completion-*.csv` retains verdicts, complete records, actual finisher
replies, the partial counterexample, first rejection, source state, migration
and journal observations, real admission, timings, traces and baseline checks.
Each CSV is below 1 MB. The successful run's compressed report diagnostic also
retains a duplicate-field extraction error and a shadowed summary count; both
are report corrections, with no guest rerun. Failed expanded work is archived
after this analysis and extracts are pushed. README commands reproduce the runs.
