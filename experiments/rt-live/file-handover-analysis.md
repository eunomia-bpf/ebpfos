# Live handover while a sibling keeps its old view

Both co-running process groups now trial the opposite31-export file/memory
view while a helper thread keeps the inherited old view. The main thread's
mmap policy changes, the helper executes through the old policy after waking,
and main-thread rollback restores its old policy while preserving the helper's
shared inode write. Four final KVM boots pass32 such cases:24 in the separate
native/observed/probe-free primary arms and eight in a probe-free repeat.
**Coverage remains31 exports/group,23 witnessed names,41 target graphs.**
The latest frozen whole-image ledger is **3,282;this step adds0 names**.
Scheduler292/827,VFS186/1,684 and BusyBox163/1,012 likewise gain0 here.
[Handover receipts](../../archive/experiments/rt-live/file-handover-data/handover-receipts.csv),
[headline](../../archive/experiments/rt-live/file-handover-data/headline.csv),
[canonical cuts](../../archive/experiments/rt-live/file-handover-data/canonical-cuts.csv).

The workload pins the candidate view before closing producer descriptors.
At each trial a new helper inherits the old selection and blocks in the real
pause entry. The main thread observes that entry, then begins its existing
cold view trial through the native bpf syscall switch boundary. It creates a
mapping under the candidate, wakes the helper, waits for its mapping/write,
rolls back and creates another mapping under the old policy. The helper stays
alive until after rollback, then joins before its explicitly owned guarded
stack is unmapped. No per-function adapter, kernel, compiler, verifier/budget,
KOperation, native helper or ordinary-call-path change is made. All78 previous
target objects/field files/manager/observer/manifest inputs are byte-identical.
[Workload](file_handover.h),
[unchanged inputs](../../archive/experiments/rt-live/file-handover-data/unchanged-execution-inputs.csv).

Selection is **per calling task**, not an atomic thread-group broadcast.
Clone inherits its own immutable view lease; switching the main thread does
not change a sibling's table or reclaim its blocked frame. The task selector's
existing native-bpf-entry check supplies current-task quiescence. These
bounded cases exercise sibling overlap; they do not add general all-thread,
IRQ or arbitrary internal-entry quiescence. Both process groups still use
the original shared inode/page cache, with per-process mm and sibling-shared
mm respectively. The compatibility table distinguishes checked observations
from assumed original Linux locking/lifetime contracts.
[Obligations](../../archive/experiments/rt-live/file-handover-data/compatibility.csv),
[bound entries](../../archive/experiments/rt-live/file-handover-data/compiled-bindings.csv).

The existing eager version may add MAP_POPULATE only to a PROT_READ,
MAP_SHARED mmap call; the demand version leaves flags alone. The probe reads
four PTE-present bits from its own pagemap before touching the new mapping.
This measures mapping population, whereas mincore would measure shared
page-cache residency. For group0,the main trial has0 present pages while the
old helper and rolled-back main each have4;group1 has4,0,0 respectively.
Every helper's byte120+group remains visible after rollback. Each worker TGID
also has exactly four witnessed mmap calls to the opposite version and five
old-version pause calls, including its initial main pause. Counters key TGIDs;
thread attribution comes from the synchronized main/helper receipts and PTE
observations, not from a per-thread observer counter.
[Routing](../../archive/experiments/rt-live/file-handover-data/handover-routing.csv),
[all handover checks](../../archive/experiments/rt-live/file-handover-data/handover-checks.csv).

The native oracle boots the same retained L1-enabled Linux7.1.8#6 separately
with no target programs loaded. It explicitly supplies MAP_POPULATE at the
matching eager-policy probe calls; this is a native-policy oracle, not identical
input flags to an unspecialized native mmap. The existing full file/mm,
GS/fork/exit,partial byte/length inverse,EFBIG/O_APPEND and lost-selection-reply
regressions run afterward, including BusyBox file applets. The handover trials
precede those applets; no simultaneous BusyBox/handover claim is made.
Each final boot passes **8,020 child+16 supervisor checks**,errors0.
Each compiled primary matches **7,894 native child+12 table/policy
observations** after126 common controller/attribute/rendezvous/frame receipts
are excluded. Six merge negatives and four supervisor dispatch controls per
compiled primary remain separate. The probe-free repeat matches the complete
ordered native child table as well. The128 final exit lifecycle receipts now
retain raw wait statuses and signals;all expected statuses pass,signals0.
[Arms](../../archive/experiments/rt-live/file-handover-data/arms.csv),
[differential](../../archive/experiments/rt-live/file-handover-data/differential.csv),
[excluded controls](../../archive/experiments/rt-live/file-handover-data/control-scope.csv),
[repeat](../../archive/experiments/rt-live/file-handover-data/repeat-summary.csv),
[lifecycle](../../archive/experiments/rt-live/file-handover-data/lifecycle-with-wait-status.csv).

The observed primary records **3,516 compiled calls**. Both primary compiled
boots retain41 graphs through pending restoration and then release41→31→0;
410 graph checks pass. The probe-free repeat adds205 checks with the same
lifetime sequence. Ten primary manager loads remain56,389/1,000,000 processed
instructions. The unchanged canonical resident-view reader covers only the
three primary arms:31 exports,3,516 calls,410 graph checks. Its fixed diagnostic
field describes its supported immediate-observer arm, not this run's separate
initial/repeat tables. No timing study runs;median/tail costs stay unmeasured.
[Per-function calls](../../archive/experiments/rt-live/file-handover-data/per-call.csv),
[lifetimes](../../archive/experiments/rt-live/file-handover-data/compiled-lifetime-counts.csv),
[repeat graph checks](../../archive/experiments/rt-live/file-handover-data/repeat-leases.csv),
[canonical readback](../../archive/experiments/rt-live/file-handover-data/canonical-reader.csv).

An initial three-boot cohort used default pthread stacks. All24 handover cases
passed and native/observed boots had0 errors, but the probe-free boot had eight
failed checks in a later forked raw-thread-exit case. Its helper never published
a receipt. The guest logs a userspace segfault at address0,IP0x6fcfec;the retained
binary resolves that instruction to a destination store in
__memcpy_avx_unaligned_erms. There is no call stack or established root cause.
A stack-cache interaction is a hypothesis. Explicit handover-owned guarded
stacks isolate that fixture state;four final boots pass, but this is **not a
causal fix or a general pthread-stack-cache correctness claim**. The entire
initial cohort,exact source/binary/build receipt and crash disassembly remain
retained with0 primary comparison credit. The unresolved failure remains a
limitation of this result.
[Initial cohort](../../archive/experiments/rt-live/file-handover-data/initial-diagnostic.csv),
[raw failed checks](../../archive/experiments/rt-live/file-handover-data/initial-failures.csv),
[crash identity](../../archive/experiments/rt-live/file-handover-data/initial-crash.csv).

These are policy specializations on original shared Linux memory/file
algorithms, not two independently replaced stateful algorithms. Code rollback
preserves the helper's write intentionally; it does not infer an effect inverse
or recover process death. Layouts do not change. GeneralPoCs5/6 remain
unaccepted and their closed timebox stays closed. The earlier conflicting
SQLite-policy usefulness result is unchanged;this is no new benefit study.

Raw: `results/rt-file-handover-20261018-01/`. Three CRC-checked ZIPs retain
final inputs/SDK/source/tools,all seven actual guest outputs and the initial
cohort's differing source/binary. The execution image and the three inherited
component triples remain at their cited prior retained paths. Expanded owned
build/guest/code duplicates retire only after this evidence is pushed.
[Archives](../../archive/experiments/rt-live/file-handover-data/archives.csv),
[image](../../archive/experiments/rt-live/file-handover-data/replay-image.csv),
[inherited triples](../../archive/experiments/rt-live/file-handover-data/artifacts.csv).

After execution commit `356ed97e9` pushed, cleanup removed **2,900 owned
expanded files /49,184,768 allocated bytes summed by path** from this scoped
build,seven guest outputs and crash disassembly. This is not net filesystem
reclamation. Three ZIPs pass CRC;all14 retained archive/image/inherited triple
paths keep identical hashes. Archive readback recovers32,080 passing final
child checks,32 handovers and128 lifecycle receipts,plus the initial cohort
with its eight failed child checks intact. The canonical primary reader still
accepts31 exports,3,516 calls and410 graph checks. One RT input/toolkit root
remains289 files,190,100,816 logical bytes/191,172,608 allocated path bytes,
under3GB.
[Removed](../../archive/experiments/rt-live/file-handover-data/cleanup.csv),
[retained](../../archive/experiments/rt-live/file-handover-data/retained.csv),
[final readback](../../archive/experiments/rt-live/file-handover-data/post-retirement-readback.csv),
[initial failure readback](../../archive/experiments/rt-live/file-handover-data/initial-post-retirement-readback.csv),
[remaining tree](../../archive/experiments/rt-live/file-handover-data/remaining-builds.csv).
