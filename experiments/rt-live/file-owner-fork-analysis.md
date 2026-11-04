# A copied code owner must not release its parent's shared descriptors

The cold runtime now enforces its existing one-owner-per-task contract before
selection or descriptor release. In a real CLONE_FILES child,the old copied
owner closes its parent's current-view descriptor;committing a copied active
trial closes the parent's backup and makes its rollback return EBADF.
One pre-fix KVM boot records **four lost descriptors,two failed rollbacks and
ten failed checks**. Each final compiled boot instead records **four EXDEV
refusals,two successful fresh child-owned lifecycles,no lost descriptors and
no diagnostic repair**. The parent retains normal rollback.
[Before/after cases](../../archive/experiments/rt-live/file-owner-fork-data/owner-fork-cases.csv),
[summary](../../archive/experiments/rt-live/file-owner-fork-data/owner-fork-summary.csv),
[raw failures](../../archive/experiments/rt-live/file-owner-fork-data/before-failures.csv).

The [owner API](task_view_trial.h) uses the existing initialized word for0 or
the creating TID. Its layout stays20 bytes;ordinary component calls never
read this record or execute its gettid check. Init,begin,finish and close check
ownership before touching the selection or owned descriptor leases;choose
uses the same checked begin. Keep the creator alive and callers in its PID
namespace. This protects cooperating API callers against an accidental copied
owner;it is not a security boundary against forged user records or arbitrary
close/dup operations outside the API. A child can initialize its own fresh
owner and use independently duplicated leases in the same shared FD table.
[Representation](../../archive/experiments/rt-live/file-owner-fork-data/owner-representation.csv),
[checked obligations](../../archive/experiments/rt-live/file-owner-fork-data/compatibility.csv).

This is a source-rebuilt bootstrap change with fresh records. Old live0/1
journal records must drain rather than be reused with the new encoding.
No live journal migration or durable identity/ownership transfer is claimed.
The existing SQLite controller's two initialized-status receipts now test
logical truth instead of numeric1. C and C++ public-header clients assert the
unchanged20-byte layout,and the full SQLite controller passes source syntax
in its configured independent-object mode. This is not a new SQLite KVM run.
An initial host syntax invocation omitted that mode and the retained SQLite
header;its actual refusal stays separate from the corrected host checks and
receives no verifier/execution credit.
[Host preparation](../../archive/experiments/rt-live/file-owner-fork-data/host-preparation.csv).

The new [runtime exercise](file_owner_fork.h) runs in both existing process
groups with their31-export file/memory views. One child closes a copied idle
owner,a second commits a copied active trial,and a third uses a fresh owner.
Parent and child share the actual descriptor table but have private journal
copies. The pre-fix diagnostic pins each protected descriptor independently,
records the loss and first failed rollback,then repairs that exact numeric FD
with dup3 and retries recovery. This repair is explicit test bookkeeping;
it does not excuse the ten pre-fix failures. Final compiled runs take no repair
path. Child processes and parent share the unchanged kernel file/mm state.

Three final separate four-CPU/2GiB KVM boots—native,observed compiled and
probe-free compiled—each pass **8,064 child+16 supervisor checks**,errors0.
Each compiled boot matches **7,912 native child+12 table/policy observations**
after152 common controller/attribute/owner/frame receipts are excluded.
The native arm has no compiled owner:its scripted owner-result controls are
explicitly excluded,not counted as a native proof of the ownership guard.
Six merge negatives and four supervisor dispatch controls per compiled boot
remain separate. All24 old-helper/main-policy handovers,96 exit/GS lifecycle
cases,BusyBox file-app workloads,partial file inverses,EFBIG/O_APPEND and
lost-selection-reply recovery checks pass in the final three boots.
[Arms](../../archive/experiments/rt-live/file-owner-fork-data/arms.csv),
[differential](../../archive/experiments/rt-live/file-owner-fork-data/differential.csv),
[excluded controls](../../archive/experiments/rt-live/file-owner-fork-data/control-scope.csv),
[handover](../../archive/experiments/rt-live/file-owner-fork-data/handover-receipts.csv),
[lifecycle](../../archive/experiments/rt-live/file-owner-fork-data/exit-receipts.csv).

Coverage stays **31 exports/group,23 witnessed names,41 retained graphs and
62 bindings**. The observed boot records3,518 actual compiled calls;410 graph
checks retain41 through pending restoration,then release41→31→0. Ten primary
manager loads remain56,389/1,000,000 processed instructions. All78 preceding
target objects,field declarations,manager,observer and manifest inputs are
byte-identical. There is no kernel,compiler,verifier/budget,KOperation,native
helper or hot-dispatch change. The unchanged canonical resident-view reader
accepts31 exports,3,518 calls and410 graph checks. The latest frozen global
ledger is **3,287 linked names;this step adds0**. Its scheduler/VFS/BusyBox
cuts likewise gain0 here. No whole-image batch or timing study runs;median/tail
costs remain unmeasured.
[Unchanged inputs](../../archive/experiments/rt-live/file-owner-fork-data/unchanged-execution-inputs.csv),
[per-function calls](../../archive/experiments/rt-live/file-owner-fork-data/per-call.csv),
[canonical readback](../../archive/experiments/rt-live/file-owner-fork-data/canonical-reader.csv),
[headline](../../archive/experiments/rt-live/file-owner-fork-data/headline.csv),
[cuts](../../archive/experiments/rt-live/file-owner-fork-data/canonical-cuts.csv).

The native oracle is the same retained L1-enabled Linux7.1.8#6 booted separately
with no target programs loaded,not a new upstream-stock image. The mmap probe
supplies matching native eager-policy flags as previously documented. Original
kernel algorithms/locking remain behind checked boundaries. The earlier
userspace memcpy fault remains **unresolved and not explained by this demonstrated
owner misuse**:five diagnostic default-stack boots failed to reproduce it,
as recorded in the [separate replay](file-fork-debug-analysis.md). These are
bounded ownership and rollback checks,not independent replacement stateful
algorithms,general shared-state proof or generalPoC5/6 acceptance. Their closed
timebox and the earlier usefulness experiment's scope stay unchanged.

Raw: `results/rt-file-owner-fork-20261018-01/`. Three CRC-checked ZIPs retain
final input/source/SDK/tool and legacy-client dependency closures,all four
actual guest outputs,and the differing pre-fix source/binary/build receipt.
The execution image and inherited canonical component triples remain at their
cited retained paths. Expanded owned build/guest duplicates retire after this
evidence is pushed. [Archives](../../archive/experiments/rt-live/file-owner-fork-data/archives.csv),
[image](../../archive/experiments/rt-live/file-owner-fork-data/replay-image.csv),
[inherited triples](../../archive/experiments/rt-live/file-owner-fork-data/artifacts.csv).

The preceding diagnostic execution59ca0db9a is pushed and its expanded build
and five guest outputs are retired:3,031 owned files/43,950,080 allocated bytes
summed by path. Its three CRC replay ZIPs and image remain hash-identical;
608 lifecycle receipts read back. This cleanup is committed with this step.
[Diagnostic retirement](../../archive/experiments/rt-live/file-fork-debug-data/cleanup.csv).

After owner-fix execution commit `b54b2b324` pushed,cleanup removed **2,379
owned expanded files /40,275,968 allocated bytes summed by path** from this
scoped build and four guest outputs. This is not net filesystem reclamation.
Three ZIPs pass CRC;all14 retained archive/image/inherited triple paths keep
identical hashes. Archive readback recovers24,192 passing final child checks,
18 owner-fork and96 exit lifecycle receipts,with all ten pre-fix failed checks
preserved. The unchanged canonical reader still accepts31 exports,3,518 calls
and410 graph checks. Together with the preceding diagnostic retirement,this
turn pruned5,410 owned files. One RT input/toolkit root remains289 files,
190,100,816 logical bytes/191,172,608 allocated path bytes,under3GB.
[Removed](../../archive/experiments/rt-live/file-owner-fork-data/cleanup.csv),
[retained](../../archive/experiments/rt-live/file-owner-fork-data/retained.csv),
[final readback](../../archive/experiments/rt-live/file-owner-fork-data/post-retirement-readback.csv),
[pre-fix failure readback](../../archive/experiments/rt-live/file-owner-fork-data/before-post-retirement-failures.csv),
[remaining tree](../../archive/experiments/rt-live/file-owner-fork-data/remaining-builds.csv).
