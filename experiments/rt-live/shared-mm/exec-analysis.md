# A per-process component survives fork and exec without producer descriptors

Three final,separately booted native/compiled KVM guests pass **51 functional
checks and44 graph-lifetime checks**,with zero failures. The observation arm
records **nine expected/nine actual compiled calls:five mmap and four munmap**.
After the creator exits,its descendant execs a fresh native stimulus and uses
both exports of its inherited size-aligned memory component. The peer keeps
its page-rounded version. [Summary](../../../archive/experiments/rt-live/shared-mm/exec-data/summary.csv),
[routing](../../../archive/experiments/rt-live/shared-mm/exec-data/routing.csv), [checks](../../../archive/experiments/rt-live/shared-mm/exec-data/checks.csv).

## The task keeps the code lease across a new executable

The two original leaders use CLONE_VM with independent descriptor tables and
process groups. They select their whole two-export views,drop all producer,
observer and source-program descriptors,and create their original shared
file mappings. The controller drops its producer views too. Unused versions
retire;both selected versions remain live. Group0 forks and exits. Its child
has a private forked mm,then exec replaces that mm entirely. The peer retains
the original common mm and its VMAs;the exec descendant does **not** continue
sharing that mm. A memfd control mapping provides shared observations across
the address spaces.

Before exec,the child keeps only that control memfd,a native read gate and
three CLOEXEC controls:backing file,request map and request program. It snapshots
source descriptors above the fixed destination interval before dup3,so source
number collisions cannot replace an unread source. Exec closes all three
controls in each compiled guest. The native oracle has only the real backing
control;the two unused manager slots are already absent. Thus there are seven
actual CLOEXEC closures across three final guests and nine checked absent fd
slots,without claiming the native guest owned manager descriptors.

The fresh [freestanding native executable](exec_worker.c) has no libc startup
allocations. Its first explicit mmap maps the control memfd through the inherited
size-aligned root;it then makes and unmaps a temporary anonymous mapping through
both selected exports. The kernel's real syscall entry supplies the call path.
It never loads a program,reopens a view or calls the BPF control manager.
Actual per-PID/per-version/per-function counters include the extra control-map
call,derived from admission metadata. These are already-counted source functions;
no unique-function coverage is added.

The controller verifies `/proc/<pid>/exe` names the fresh executable,then samples
`/proc/<pid>/stat` and `/proc/<pid>/syscall`:all three final guests show state
**S**,syscall **read(0)**,descriptor **241**. The child is blocked on that native
read while its selected view owns both memory roots. Creator observers are
removed,including their loaded objects,before both graph IDs are checked live.
The uninstrumented compiled guest establishes ownership without any observer;
in the observed guest,the peer observer remains until its later calls finish.
[Actual exec/read receipts](../../../archive/experiments/rt-live/shared-mm/exec-data/exec.csv), [leases](../../../archive/experiments/rt-live/shared-mm/exec-data/leases.csv).
This is a sleeping native read with a resident selected table,not a sleeping
invocation of a selected memory export.

After the gate opens,the exec descendant exits and both of its graph IDs
become absent while the peer's pair stays live. The peer reads and splits/
restores the creator's original VMA,makes its own temporary mmap/munmap pair,
removes both persistent mappings,restores native selection and exits. Its
remaining pair retires. Program-ID absence requires ENOENT;it does not time
RCU-delayed physical code-page reclamation. The root controller also remains
an owner of the original mm.

## Existing calls and compatibility remain unchanged

The [lease controller](lease_demo.cpp) and [native workers](lease_worker.c)
now accept this optional exec stimulus. The runner can build/package the fresh
native helper;default non-exec behavior remains. The task-view kernel and generic
component loader are unchanged. All16 executable section records for the eight
memory bodies are byte-identical to the preceding component experiment.
**Zero new per-call instructions or timing samples** are introduced.
[Code comparison](../../../archive/experiments/rt-live/shared-mm/exec-data/code.csv). Existing syscall-table pointer loading
and indexed indirect dispatch remain;total binding overhead stays unisolated.
The last whole-image sample distribution belongs to Batch19,not a fresh memory
component cost estimate.

[Compatibility obligations](../../../archive/experiments/rt-live/shared-mm/exec-data/compatibility.csv) explicitly cover
representation,synchronization/lock order,ownership/lifetimes,callbacks,
in-flight calls and migration/rollback. Linux mm/VMA/file layouts and native
allocator/unmapper locking remain unchanged. Only native fixture control storage
is source rebuilt;there is no live kernel layout migration. Stage rendezvous
bounds the tested schedule. The two manually proposed hint algorithms retain
the same native allocator;this is not a general mixed-version invariant proof,
two stateful scheduler/allocator policies or autonomous agent evolution.
Kernel workers/IRQ propagation,arbitrary internal-function routing,sleeping
selected frames and a fully compiled runtime remain open. Native restoration
changes future calls and preserves committed effects;PoC5's separate joint
layout/effect inverse recovery is not enlarged.

## Regression and independently pulled arrival failures

Three fresh non-exec two-export guests pass **45 functional/36 lifetime checks**
and eight actual compiled calls. The final reader reproduces all15 historical
two-export/single-export lease tables byte-for-byte.
[Fresh regression](../../../archive/experiments/rt-live/shared-mm/exec-data/legacy/summary.csv), [readback](../../../archive/experiments/rt-live/shared-mm/exec-data/regression.csv).
The first exec triplet had51/44/nine passing observations too,but did not sample
the blocked read's process state. It is retained separately and excluded from
the stronger blocked-read acceptance. Its historical extraction does not invent
new state columns. [Attempts](../../../archive/experiments/rt-live/shared-mm/exec-data/attempts.csv), [initial observations](../../../archive/experiments/rt-live/shared-mm/exec-data/initial/summary.csv).
All nine boots complete with zero reported failures;the three cohorts' counts
remain separate.

An independent bounded **seven-complete-offer** cut from WK's completed table
produces **zero live-entry objects**. Five retain absent entry trace sites:
`probe_sched_wakeup`,`l_stop`,`trace_user_fault_get`,`trace_user_fault_put`,
`unregister_trace_event`. `s_stop.7591` and `t_stop.7628` retain exact
`native_entry_abi/missing_source_or_native_entry` diagnostics;the first also
records `native_entry_identity`. No ambiguous source/native identity is guessed,
non-traced entry is patched ad hoc or check relaxed. Actual logs,source units,
authorities and command are archived. [Preparation](../../../archive/experiments/rt-live/shared-mm/exec-data/arrival-preparation.csv).
No zero-gain whole-cohort runtime replay or whole-image compiler/admission batch
is run. **Whole image linked in place remains2,334 together,kernel/sched268,
canonical BusyBox144/1,012.**

Raw final:`results/rt-mm-exec-20261017-01/checked/kvm/`;non-exec regression:
`legacy/kvm/` under that result directory;initial exec:`kvm/`. All nine use
4 vCPUs/2GiB,TSC selected/read back before and after. Native Linux is booted
separately. [Final actual image hashes/versions](../../../archive/experiments/rt-live/shared-mm/exec-data/images.csv),
[legacy images](../../../archive/experiments/rt-live/shared-mm/exec-data/legacy/images.csv),[initial images](../../../archive/experiments/rt-live/shared-mm/exec-data/initial/images.csv)
identify the retained task-entry L1 and native images,not the later kernel
gitlink. LLVM18.1.3,existing L1 extensions,inherited2,048-subprogram ceiling and
1,000,000 processed-instruction limit stay unchanged. No kernel,verifier,JIT,
KOperation or ordinary dispatch change;no upstream-stock whole-kernel claim.

[Checked archives](../../../archive/experiments/rt-live/shared-mm/exec-data/archives.csv) retain both actual frozen source
snapshots,original/policy IR,scalar-policy obligations,all memory objects,
controllers/probes/fresh executable,prepared metadata,commands/build logs,
final and historical extraction,and nine complete guest observations. Both
pass full CRC readback. Shared SDK,images and earlier source replay archives
remain inputs. Completed owned build/raw copies retire after this analysis
and extracts are pushed;two reusable RT build roots stay below3GiB.

After `ceea76ec5` was pushed,[retirement](../../../archive/experiments/rt-live/shared-mm/exec-data/retirement.csv) removed 995 completed files/26,411,008 allocated bytes across seven owned build/raw/preparation paths. Raw directory citations above are historical. All7,005 canonical cohort/repair object-authority-final-IR references,both manifests,runtime quarantine,both image pairs,and six component/exec replay archives remain hash-identical. Compact observations reproduce26 functional CSVs byte-for-byte,keeping initial and checked scope distinct. [Readback](../../../archive/experiments/rt-live/shared-mm/exec-data/retirement-checks.csv). No live reader or foreign path was removed;two reusable RT roots remain below3GiB.
