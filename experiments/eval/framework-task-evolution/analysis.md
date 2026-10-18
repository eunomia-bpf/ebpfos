# Task-scoped evolution through the shared measurement framework

The common client now measures the public named **caller-task** interface.
Four real KVM boots pass **2,400 workload jobs:1,600 SQLite jobs and800 windows
containing8,000,000 mmap+munmap pairs**. Every job also passes six aligned/unaligned
offset controls,14,400 in total. One generated guarded mmap proposal is verified,
selected for the service's descendants,measured and rejected. All100 actual
priced future SQLite jobs run natively. [Results](summary.csv),[decision](measurement-decisions.csv),
[actual future work](future-execution.csv),[all functional controls](checks.csv).

Raw: `results/wk-framework-task-evolution-20261018T105901Z/`.
The already-linked hook-free target is `__x64_sys_mmap`. The baseline object is
reused byte for byte from RT's retained task derivation;only the proposed source
unit is emitted again. The existing ordinary LLVM composer guards the original
first scalar load at zero,folds its equal continuation and retains the complete
unequal fallback. Source relocation uses the matching-image tool before the
proposal. This is one explicit proposal,no adaptive search or new compiler rule.
The original retained object and proposed unit have different preparation
recipes;their measurements do not isolate the scalar guard as a compiler cause.
Native Linux is the differential baseline;sched_ext has no hook at this memory
wrapper. Native ksys_mmap_pgoff still owns VM allocation/permissions/lifetime;
all-eBPF closure remains unmeasured,and no placeholder callee is introduced.

The measured client uses the existing task service's `exec` command. Its selected
children inherit the chosen view;the unselected measurement client concurrently
forks the same argv on CPU1. Selected jobs stay on CPU0. Both groups share one
running kernel. The separate native-before/after boots load no target/service.
In resident boots,the adjacent native and compiled phases use the same RPC,
fork/exec/wait/drain transport. Four rounds alternate native/original/native/
proposal/native and its reverse,with four samples/one warmup per workload/phase.
[Plan](plan.json),[primary job PIDs](measurement-jobs.csv),[peer receipts](measurement-peers.csv).

The explicitly removable counted arm records **401,880 actual compiled entries**.
Forty selected mmap jobs have10,023 entries each and40 selected SQLite jobs have24,
accounting for the entire aggregate in this run. These are **whole-job** counts,
including loading/validation;they are not timer-delimited target-call counts.
The reader joins actual exec PIDs/TGIDs,checks every native-phase/peer count is0,
requires PID totals equal aggregate counts,and completes this check before
pricing. All observers attach,with0 reported recursion misses. No observer is
present in pricing. PID map saturation would fail the aggregate comparison;
no missing count is silently promoted. [Engagement](measurement-task-engagement.csv),
[aggregate](call-counts.csv),[actual service selections](task-journal.csv).

Probe-free selected SQLite inner work has paired ratios **1.033× original and
1.020× proposed** against the faster same-round native sample. Global medians
are16.536ms native,16.439ms unchanged and16.865ms proposed;paired comparisons keep
all orders/samples rather than substituting a ratio of these medians. Complete
exec/RPC walls give the decision **4.06% worse** than the faster native/reference
baseline,0/16 qualifying5% wins,and0 projected credit on the fixed100-job horizon.
It rejects and restores native. The counter-only decision also rejects;it has
no pricing credit. Native-only labels and the unselected peer retain their
measured drift. No repeatable SQLite improvement is established.
[Inner contrasts](application-contrasts.csv),[all medians/ranges](application-summary.csv),
[outer decision pairs](measurement-contrasts.csv).

Mmap+munmap pair means are1.019× unchanged and1.035× proposed in the probe-free
arm. These include both syscalls and VM work,not an isolated mmap-call or
binding price. Native-only sham ratios span1.031–1.186 across proposed/original
labels,so the pair data cannot establish a stable small dispatch penalty.
The task route retains its existing table selection/indirect call;zero per-call
overhead is not established. The earlier ordinary PID-getter cost experiment
remains a separate measurement on its own image.

All20 actual root instances load with a named prototype-safe mmap marker.
Real helpers remain in each loaded object. The per-subprogram extract attributes
only positively named universal messages;object success is separate. Task views
are checked by actual descriptor preparation,selection/restoration receipts and
PID observations;this route does not overwrite global entry bytes. Logical
catalog bindings and actual root JIT exports remain visible. No forced-failure,
atomic group update,code-state inversion or general worker/IRQ/shared-state
compatibility is claimed. [Subprograms](per-subprogram.csv),[loads](loads.csv),
[logical bindings](bindings.csv),[root exports](root-code.csv).

All guests read the same retained L1 image in place,SHA256
`e927876bb64a685f7b684c922f89fd8d961f6200a964e8a1b18d7b36836f996f`,
with4 vCPUs/2048MiB and TSC before/after. The inherited subprogram ceiling remains
2048 versus upstream256;instruction budget1,000,000 is unchanged. No kernel,
verifier semantics,field authority or native boundary contract changes.
The cold controller consumes a complete committed source snapshot plus this
step's observer change;concurrent task-service work is neither consumed nor
committed here. Clang/LLVM18 and the retained libbpf/authority SDK are used.
[Contexts](contexts.csv),[consumed inputs](inputs.csv).

Priced catalog verify/materialize/link median21.703ms and actual task restoration
median270.175µs include IPC/journal work. Native noop median245.425µs stays
separate. Neither is a machine-wide or isolated patch pause. The complete
priced guest interval through decision is8.317s. Known preparation19.0s is a
**sum of recorded command durations**,including the initial missing SQLite header
refusal. The setup clock origin was not persisted before that failure;the resume
cannot recover unrecorded intake/repair gaps. The charged27.310s is consequently
a measured lower bound,also excluding historical input/image work and current
boot/counted transport. No absolute clock values from different machines are
subtracted. [Observed costs](host-costs.csv),[command costs](measurement-command-costs.csv).

The first host workload build lacks sqlite3.h. Its actual refusal is retained;
the resume imports the existing retained public header and builds only the
workload client. It does not redo baseline/proposal units or shared runtime/tools.
Future preparation persists the clock origin and refuses host resume after inputs
have been consumed. A separate first extraction passes a plain generated CSV to
the compressed guest reader;BadGzipFile is retained and corrected without KVM.
The common observer builder reproduces the actual executed observer byte for byte
([builder readback](builder-readback.csv));that postmeasurement host control is
not charged as an observed deployment stage.

This moves per-process work and the decision loop onto the product interface,
with6 PID-isolation controls,a before-pricing refusal control and the earlier10 measurement controls passing.
It adds **0 linked originals/0 new witnesses**;the whole-image headline is unchanged
by this study. One priced proposal rejects,the100 future jobs execute native,
andPoC8 remains stopped/unaccepted. The result is bounded functional per-process
specialization on an already-supported wrapper,not arbitrary stateful component
compatibility or an accepted end-to-end low-cost evolution claim. The [compressed archive](archive-readback-01.csv) retains actual executables,small
units,source snapshots,readers andexports;no canonical image,IR or BTF is copied.
[Independent replay](independent-readback.csv) reproduces all24 primary tables
with0 compiler/KVM calls. [Retirement plan](retirement-plan.csv) retains this owned
build andolder framework-measurement raw until their analysis/CSV are pushed.

After pushed analysis/key CSV readback,[retirement](retirement.csv) removes52,236,288 allocated regular-file bytes of this owned build andolder framework measurement raw payload. All primary tables replay after deletion. Latest two full scoped payloads areframework evolution/framework task evolution;older scoped raw isZIP-only. Active census andcanonical inputs areuntouched.
