# Switch a group of actual BusyBox filesystem entries

Three admitted Linux callbacks now execute from one compiled component object
per version on real inode, dentry and file objects: `inode_just_drop`,
`pid_delete_dentry` and `shmem_file_open`, with the closed `generic_file_open`
helper. The original file-open body writes live `file.f_mode`. Compiled C loads
the programs with their field authority, owns their entry registrations,
publishes all three replacements and reverses a partially refused publication.
Separate native and compiled KVM guests match 256 explicit file cases and eight
BusyBox workloads. Eight switches start with an old callback in flight.

[Analysis](analysis.md) and [extracted checks](data/checks.csv) explain the
exclusive typed L1 attachment, 19 refusal/return controls, measured overhead,
all preparation failures and the earlier 130-check registration regression.
Publication is per entry with unchanged shared layouts. Atomic publication of
incompatible layouts and general source effects remain separate obligations.

Reproduce against the retained matching image and source/compiler archives:

```sh
python3 experiments/rt-component-runtime/native-entry/run.py \
  --out results/rt-native-entry-replay
python3 experiments/rt-component-runtime/native-entry/extract.py \
  --run results/rt-native-entry-replay \
  --regression results/rt-native-entry-rseq-regression-20261014-01 \
  --out /tmp/rt-native-entry-replay-tables
```

`run.py` restores the frozen component/runtime compilers separately and the
measured field tool from run13. It reads the execution image's four retained
native LTO units in place; `--source-group` can instead use the small retained
`source.bc.gz`. The native oracle boots separately on the same image and keeps
native bodies throughout. `build_image.py` rebuilds four generic tracing
objects and relinks the existing native thin archive; it does not run an eBPF
whole-image batch. The C++ controller is syscall transport and observation;
publication/recovery policy is `runtime/link/compiled/tracing_set.c`.

[Complete registration removal/reactivation](lifecycle-README.md) adds a
compiled inverse cursor, per-set lifecycle epochs and partial-bind reversal
to this same filesystem group, measured under BusyBox in separate KVM guests.

[Directory flags and mapping accounting](setup-README.md) apply the same
compiled runtime to two more WK-admitted originals, with actual BusyBox
attribution, live mm counter readbacks and the previous lifecycle retained.

[Argument-stack limits](exec-README.md) adds the original `bprm_stack_limits`
to that group. Actual exec calls remain in one version while switching;
successful exec and E2BIG results match separate native Linux at three stack
limits, including many-small-argument pointer-space refusals.

[Fair-scheduler state and eligibility](sched-README.md) extends the same group
with original `avg_vruntime` and `vruntime_eligible`. Both versions execute on
live run queues under BusyBox, with source field authority, synchronous
publication and post-removal call conservation.

[Scheduler load decay](load-README.md) adds original `__accumulate_pelt_segments`
to the six-entry group and checks both compiled versions against512 recorded
native Linux input/return tuples each. The candidate `entity_lag` retains its
missing-native-BTF-entry refusal and receives no execution credit.

[Initial publication recovery](bootstrap-README.md) fixes a descriptor-shortage
counterexample in the first binding sequence. Fresh groups start ABSENT and
publish through the compiled group ledger, so a partial initial activation
can reverse and retry while retaining binding epochs.

[VMA merge decisions](merge-README.md) adds original left/right predicates and
their shared compiled helper to the eight-entry group. Separate native/eBPF
KVM matches 256 mapping split/merge cases and passes 88 checks, plus a fresh
83-check initial-publication regression. Distinct source BTF graphs stay in
separate adapter source units before linking into one object.

[Two simultaneous components](multi-README.md) runs the eight-entry group and
the three-entry filesystem group together, with separate compiled journals,
objects and epochs. KVM passes 138 checks, sixteen held switches and sixteen
partial-update reversals; standalone VMA regression passes 88 checks.

[Unpublished candidate cleanup](prepare-README.md) records loaded programs in
a compiled journal and releases a successful prefix on a real verifier
refusal, with monotonic epochs, retry and stale-cleanup rejection. The existing
eleven entries keep their independent BusyBox switching tests.

[Actual per-CPU allocator entry](allocator-README.md) adds a third independently
published component. Twelve original entries run together under BusyBox;
181 KVM checks and a fresh161-check candidate-cleanup regression pass, with
eight more held switches and64 native-state matches.

[Process-wait component](wait-README.md): original pid_child_should_wake joins the preceding twelve entries as a fourth component, with two typed programs, eight explicit held-call releases, independent epochs and a synchronous inverse. Separate native/compiled KVM passes 230 checks, including 256 wait-status and single-reaping differentials; fresh preceding mode passes 181. [Analysis and 87 CSVs](wait-analysis.md) retain source, verifier, workload, timing and progress counterexamples.

[Resumable publication](stepped-README.md), [analysis and 95 CSVs](stepped-analysis.md):
`--busybox-stepped` drives token-bound compiled begin/step/recovery across all
four existing groups. The 323 current checks include 32 commits, 24 recoveries,
eight distinct failed prefixes, 248 unchanged-byte refusals and 116 BusyBox
outputs matching separate native Linux. A fresh preceding synchronous mode
passes 230 checks. Executable sections of all eight component objects remain
identical; this adds runtime re-entry rather than another original function.

[Cancellation and inverse re-entry](recovery-README.md), [analysis and 105 CSVs](recovery-analysis.md):
`--busybox-recovery` adds 86 checks to the preceding 323. Eight paused prefixes
cancel through compiled C, then reverse one binding per invocation. Seven
actual typed inverse refusals retain the journal; repairing only their saved
descriptor permits retry. Native and compiled KVM match all 64 outputs and
retained append effects. The separate zone candidate compiles but its actual
entry rejects after 213 verifier instructions; it is not attached or executed.
Fresh preceding publication and initial-binding-failure modes also pass 323
and 83 checks, including actual EMFILE prefix reversal and descriptor reuse.

The [fifth component](fault-README.md) is original `fault_in_kernel_space`, selected from WK's completed BusyBox-admitted set and entered by real page faults. [Analysis and CSVs](fault-analysis.md) record fourteen originals in five groups, eight held switches, an independent entry inverse, 96 exact native fault results and 256 preserved mapped-page values. Current KVM checks total 293; a fresh preceding cancellation pair retains 409. The failed whole-word Boolean observer, its width repair and full native register words remain visible. All four earlier components retain their source modules and eight authority tables.

The [native-import candidate](random-README.md) tests original randomize_page without adding a live entry: the L1 native-set filter accepts its RNG call in component SYSCALL context but refuses actual TRACING replacement. [Analysis and CSVs](random-analysis.md) record 709 current KVM checks, both unpublished descriptors closed after a real failed load, unchanged five live journals, 192 exact source/RNG observations and a fresh 293-check regression. The repaired C++ packager keeps generated helpers in .text and declared roots/native imports in their intended sections. Fourteen originals still switch under BusyBox; private calls receive no replacement credit.

The [sixth group](sigabi-README.md) switches original sigaction_compat_abi through real BusyBox signal calls. Its configured weak body is empty; no compatibility mutation is credited. [Analysis and CSVs](sigabi-analysis.md) retain 352 current KVM checks, eight held whole-call switches, 32 exact raw signal-action comparisons and an independent inverse preserving five journals. Fresh preceding native-import regression: 709 checks. The original scheduler candidate has no typed BTF entry after argument promotion, and the first libc restoration observer sees an added restorer flag; both counterexamples are retained. Live coverage is fifteen of 1012 entries, about 1.48%.

The [seventh group](tracefs-README.md) replaces original tracefs_d_revalidate through actual directory operations under BusyBox. [Analysis and CSVs](tracefs-analysis.md) record 422 current KVM checks, eight held switches, 32 lookup/file comparisons, both ordinary/eventfs contexts and exact callback result/count prefixes. Both versions conserve 1285 calls including 1149 BusyBox calls; removal preserves all six other journals. A fresh preceding pair passes 352 checks. Source modules and twelve authority tables remain unchanged; ordinary instrumented timings are retained without a zero-overhead claim. Coverage is sixteen of 1012 entries, about 1.58%.

The [eventfs lifetime follow-up](tracefs-lifecycle-README.md) and [analysis/CSVs](tracefs-lifecycle-analysis.md) exercise actual freed-bit rejections after retaining real event directories and files across eight switches, then deleting and recreating their names. Both versions match native Linux; coverage remains sixteen original entries in seven groups.

The [timestamp component](timestamp-README.md) and [analysis/CSVs](timestamp-analysis.md) add the original two-field normalizer through real ramfs updates, guest timekeeping calls and BusyBox. Its source-derived write authority is installed before verification; eight held-call switches retain seven preceding groups.

[Containing-object refusal and prepared-program reversal](owner-README.md)
checks the next original tracefs state writer at its actual entry. Both
candidates refuse the unproven enclosing-type read; compiled C reverses an
accepted program prefix, protects a later preparation from stale cleanup and
leaves all eight active component journals unchanged. Existing seventeen
entries still switch under BusyBox; no new original or layout change is counted.

[Original VMA member and nested-call publication](anon-member-README.md)
retains is_mergeable_anon_vma as a direct subprogram, observes both Boolean
results through its left caller, and holds eight real helper calls during
compiled publication. Native Linux matches64 fork/remap cases with full mapping
topology, page permissions and contents. Seventeen published entries remain;
one additional original member gains explicit execution evidence, not a new
native binding or WK admission.

The [pending-signal source contract and preparation](pending-README.md) retain an original byte-sized atomic, its exact source field authority and the actual replacement-context refusal. The compiled preparation journal reverses unpublished candidates while the existing BusyBox groups remain live; private admission is not entry execution or replacement credit.

[Pending-signal entry switching](pending-link-README.md) adds the original
`recalc_sigpending_tsk` writer as a ninth group, with actual byte-field
permission checks, eight held switches and separate native signal/BusyBox
results. See its [analysis and CSVs](pending-link-analysis.md).

[Accepted signals through failed replacement](pending-effects-README.md)
keeps queued realtime payloads across incompatible publication, failed entry
removal and retry, while BusyBox handlers complete. Separate native/compiled
KVM compares payload order, multiplicity, masks and all existing held switches;
replacement coverage remains eighteen entries in nine groups.

The [native-call entry step](random-link-analysis.md) adds original
`randomize_page` as a tenth group: 19 BusyBox entries, 80 held switches,
192 exact RNG-word/page checks and preserved native-call context refusals.
[Recipe](random-link-README.md) and [CSVs](../../../archive/experiments/rt-component-runtime/native-entry/random-link-data/checks.csv) include
the shared-filter repair and the measured instrumented call cost, which remains
above native. Complete layout migration and zero ordinary-call cost remain open.
