# Abrupt process death releases code while shared VMAs survive

Six separately booted native/compiled KVM guests pass **84 functional checks,
72 graph-lifetime checks and12 expected/actual compiled mmap/munmap calls**.
Each guest runs two process groups over one actual CLONE_VM address space.
The first triplet selects unchanged-source O0/O2 memory components;the second
selects size-aligned/page-rounded address-hint policies. Each immutable view
contains both mmap and munmap. [Summary](../../../archive/experiments/rt-live/shared-mm/kill-data/summary.csv),
[checks](../../../archive/experiments/rt-live/shared-mm/kill-data/checks.csv),[routing](../../../archive/experiments/rt-live/shared-mm/kill-data/routing.csv).

Both groups select their own version,close inherited source,producer,probe and
other-manager descriptors,and create shared memfd mappings. The controller
closes its producer views and backing descriptor. Unused views retire. The
creator blocks on a native pipe read;the controller samples its actual
`/proc/<pid>/stat` and `syscall` until state S,read0 and the correct gate fd agree.
It removes both creator observer links and objects before checking both roots
still exist. Then a real SIGKILL terminates the creator with wait signal9,
without userspace cleanup or selection restoration. All six guests retain
these receipts. [Deaths](../../../archive/experiments/rt-live/shared-mm/kill-data/death.csv),[groups](../../../archive/experiments/rt-live/shared-mm/kill-data/groups.csv).

Both creator program IDs then become absent while both peer IDs remain live.
The peer reads the creator's marker,splits and restores a page's protection,
uses its own mmap/munmap pair,and removes both original persistent mappings.
Finally it restores native selection;its own pair retires too. The shared mm,
not the dead task's component version,owns committed VMA state. The controller
also remains an owner of that mm. Program-ID absence requires ENOENT;this does
not measure RCU-delayed physical code-page reclamation. In the unobserved arm,
no attachment can stand in for task ownership at any stage.
[Lifetime receipts](../../../archive/experiments/rt-live/shared-mm/kill-data/leases.csv).

The existing [lease controller](lease_demo.cpp) and
[native stimulus](lease_worker.c) gain optional abrupt-death and specialization
modes. CLONE_VM workers use raw syscalls and private stacks/descriptor tables,
without libc or shared TLS. No kernel,verifier,JIT,KOperation,task-table loader
or ordinary dispatch change is made. All16 executable section records for the
eight memory bodies are byte-identical to the preceding exec experiment.
**Zero additional instructions in selected memory bodies and zero new timing
samples.** Existing per-task syscall-table loading/indexed indirect dispatch
remain;zero total binding overhead is not established. [Code](../../../archive/experiments/rt-live/shared-mm/kill-data/code.csv).

Four compiled guests additionally retain16 EPROTOTYPE refusals for invalid
second exports after a valid first export. A fresh separately booted exec
regression triplet passes51 functional/44 graph-lifetime checks and nine exact
compiled calls. The unchanged historical reader reproduces all nine published
final exec functional tables byte-for-byte from their retained archive.
[Construction refusals](../../../archive/experiments/rt-live/shared-mm/kill-data/view-refusals.csv),
[fresh regression](../../../archive/experiments/rt-live/shared-mm/kill-data/regression/summary.csv),
[readback](../../../archive/experiments/rt-live/shared-mm/kill-data/regressions.csv).

[Explicit compatibility obligations](../../../archive/experiments/rt-live/shared-mm/kill-data/compatibility.csv) distinguish
representation,synchronization/lock order,ownership/lifetimes,callbacks,
in-flight calls,migration/rollback and algorithmic compatibility. Actual native
and compiled BTF callable checks,source-policy restrictions and unchanged
Linux allocator/unmapper locks remain. The tested algorithms change hints over
one native allocator;they are not two stateful schedulers or allocators and
these finite schedules are not a general compatibility proof. The blocked
read is native and outside the selected exports. Sleeping selected frames,
kernel workers/IRQ propagation,automatic compatibility inference,a scheduler
policy demonstration and autonomous agent evolution remain open. Fatal exit
preserves committed VMA effects;it does not undo them or enlarge PoC5's separate
aliased-layout/effect recovery result. Only the native fixture control struct
is rebuilt;no live kernel layout migration is performed.

## Independently inspected sleeping-call refusals

A scoped attempt to add a truly blocking selected export did not yield one.
`__x64_sys_pause` has an ELF symbol but no native BTF FUNC in the actual retained
task-view image. The compiler must refuse that entry rather than invent its ABI.
For `__x64_sys_read`,unmodified source is extracted from retained canonical IR.
The first preparation refuses absent KOperation metadata;bindings against the
older source image then lack an existing terminal UD2 descriptor. Relocating
source coordinates to the actual execution image before discovering its
existing bindings clears those stops. The final preparation still refuses
**missing compiled dependency ksys_read**. No missing native registration or
compiled dependency is silently substituted. These are host preparation
results,not verifier admissions,KVM selected-read execution or linked functions.
[Exact refusal extract](../../../archive/experiments/rt-live/shared-mm/kill-data/sleeping-preparation.csv).

Two host setup failures remain separate:the first frozen controller build
omitted a relative field-authority header;the existing sibling idioms tree
repairs its source snapshot. The first binding-plugin link uses non-PIC static
SDK libbpf;the existing shared SDK library repairs that diagnostic build.
Neither failure reached KVM. [Setup failures](../../../archive/experiments/rt-live/shared-mm/kill-data/preparation-errors.csv).

**Whole image linked in place remains2,337 together,kernel/sched268,
canonical BusyBox144/1,012** at this step. These are versions of two already
counted functions;no unique-function gain is claimed. The most recent automatic
whole-image samples belong to Batch21:four instrumented functions,normal median
deltas0..+10ns,not isolated binding overhead. All2,337 individual scalar
differentials remain unknown. A separate bounded four-offer arrival cut and
its next switch point have their own execution evidence;no whole-image
compiler/admission batch is run here.

Raw:`results/rt-mm-kill-20261017-01/{kvm,regression/kvm}/`;sleeping-call
preparation:`results/rt-mm-sleep-20261017-01/`. All nine boots use4 vCPUs/2GiB,
with TSC selected and read back before/after. Native Linux boots separately.
[Actual image hashes/versions](../../../archive/experiments/rt-live/shared-mm/kill-data/images.csv),
[regression images](../../../archive/experiments/rt-live/shared-mm/kill-data/regression/images.csv) identify the retained
execution images rather than the later kernel gitlink. LLVM18.1.3,existing L1
extensions,the inherited2,048-subprogram ceiling and1,000,000 processed-instruction
limit remain unchanged;this is not upstream-stock whole-kernel admission.

[Input and observation archives](../../../archive/experiments/rt-live/shared-mm/kill-data/archives.csv) pass full CRC readback.
They preserve the frozen source tree,original/policy IR,policy obligations,
authorities,eight objects,controllers/probes,all nine guest observations,
commands,host failures and exact sleeping-call preparation diagnostics. Existing
shared SDK and execution images remain retained inputs. Completed owned scratch
and duplicate raw retire only after this analysis and extracts are pushed;
two reusable RT build roots stay below3GiB.

After `20b30ea94` was pushed,[retirement](../../../archive/experiments/rt-live/shared-mm/kill-data/retirement.csv) removed 1,521 completed files/74,866,688 allocated bytes across six owned build/raw paths. Raw directory citations above are historical. All7,014 canonical cohort/repair object-authority-final-IR references,both manifests,runtime quarantine,both image pairs,and eight component/exec/death replay archives remain hash-identical. Compact observations reproduce18 functional CSVs byte-for-byte,keeping abrupt-death and exec scope distinct. [Readback](../../../archive/experiments/rt-live/shared-mm/kill-data/retirement-checks.csv). No live reader or foreign path was removed;two reusable RT roots remain below3GiB.
