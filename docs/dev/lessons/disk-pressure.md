# Shared disk filled with duplicate inputs and raw runs

November29 case3 continuation: the coordinator reports node DiskPressure
and kubelet eviction at21:17UTC,pod recovery22:39. The23:23local reading is
20GiB available on /workspaces and67GiB on the host overlay. The coordinator's
dated instruction in docs/user-instruction.md asks for small new outputs,
reuse of existing files and no in-place compression on this volume because
in-place xz can grow host usage. This applies to that volume; it does not
change raw-data retention or authorize deleting failed runs. The active
guest path already writes new serial/archive/member outputs directly as
gzip. Continuing the original remaining arms needs no new packing,
recompression,source build or extra diagnostic guest. The live job's retained
metrics and its restarted queue receipt still describe distinct invocations.

The November6 frozen campaign reached Native and feature capture, then failed
while linking compiler plugins against Kbuild's non-PIC libbpf. Queue GC kept
only completed Source, so it deleted tasks50 and51's successful Native outputs
before retry. The same retention mechanism now keeps each rung's latest
successful Native and Source stages independently. The existing snapshot/GC
host control covers failed jobs with Native only, alongside retained Source,
active jobs and removable failed jobs with no completed stage. The compiler's
tool builder now obtains PIC libbpf from the shared toolchain; frozen jobs can
use that same artifact at their existing default source-archive path. This is
host recovery evidence, not a corpus verifier/JIT or AOT boot verdict.

Task53 then exposed a tool-build deadline that counted waiting for the one
CMake configuration lock. Sixteen submitted tool processes shared that lock;
an empty-output subprograms.so receipt ended at600seconds with BATCH_TIMEOUT,
after the corrected assembly.so link succeeded. The driver now invokes targets
sequentially without that outer deadline, letting Ninja use the job's worker
budget and stopping before the next target on an actual compiler/linker error.
The shared toolchain command can also build a selected target group under one
configuration lock, retaining the same per-tool artifacts for frozen workers.

Preparing those artifacts alone did not finish the frozen rung's tool stage:
its older descriptor-cache recipe still ran every tool invocation through the
same lock and hit further offsets.so/returns.so deadlines. The existing rung
tool materializer is now callable as a stage, taking the frozen source root
explicitly. It installs each shared artifact at the cohort's expected name and
records tools-built only after the complete tool set succeeds. The original
frozen rung then resumes at its actual completed tool checkpoint. A host
control preserves the absence of that checkpoint after a tool failure and the
original source-state record after successful preparation; no failed build is
promoted and no snapshot is edited.

The follow-up cleanup separates Native/config products from request IDs:
kernel/config/compiler/encoder inputs select one retained Native build, and
AOT links serialize in its Kbuild folder. Host controls reuse it across
different request/document identities and rebuild for a changed config.
Completed Source/pool producers can retire duplicate frontend dumps and
pre-pool objects; active consumers and explicitly pinned files remain.
The same host control retains Native products while deleting a regenerable
frontend file. A4GiB/3GiB free-memory/storage control also admits a light job
without inheriting the heavy job's12/20/15GiB requirements. These are host
framework controls, not current-campaign A/B acceptance.

Native units also embed their Kbuild directory in DIFile and source-scope
metadata. Request-local Native builds therefore made otherwise identical
units miss the shared Source cache. Native now builds in its shared cell,
from a read-only `/workspaces/store/kernel/<tree>/` archive; debug-info readers
can reopen kernel files after the producing repository snapshot is retired.
The second queued rung run must still demonstrate function-result reuse;
stable paths alone are not evidence of that acceptance.

Kernel changes also change the shared build cell. Native therefore maps
both real roots to fixed debug/macro prefixes, normalizes module filenames
before LTO assigns private names, and fixes Kbuild's timestamp/user/host
inputs. Filesystem consumers resolve the virtual paths through the shared
debug-path accessor. Source cache keys use the existing C++ BTF model's
type/prototype/tag/variable-linkage projection rather than unrelated native
instruction bytes or final addresses; full image identity still keys A/B.
The tracked incremental-verifier experiment compares every other unit and
the production Source recipe keys before any expensive reuse trial. Its
complete rung-1 acceptance is pending until the queued experiment executes.

The [rung-1 source input transport](../../../experiments/aot/a3d/rung1/source-inputs/analysis.md)
finds a separate boot-input limit: QEMU rejects the complete BPF input initrd
before Linux starts. The shared guest loader now stages AOT inputs on a
read-only virtio disk and identifies it by serial. The first large extraction
then reaches tmpfs's default root quota; a ramfs temporary root avoids that
quota. Focused host and KVM controls preserve input bytes and permissions,
serial-identified device contents and successful staging cleanup. These launch
failures supply no compiler or JIT verdict. The complete-source retry remains
pending, and its inputs still need to fit available guest RAM.

The October31 UNITS source run repeated this with a per-rung expanded build
beside a shared cache retaining every successful opt intermediate. Superseded
UNITS builds were retired after their compressed completion receipts were
saved. The existing source driver now reuses one current build directory and
the shared terminal-result cache; it retains source units, final IR, objects
and logs rather than all intermediate IR. Existing cache collection removed
unneeded intermediate blobs while preserving terminal artifacts and active
readers. Durable source bytes stay under `/workspaces` until their consumer
retains them; extraction scratch is unlinked after that copy. Focused cache,
source-retention and real KVM controls are recorded in the
[UNITS experiment](../../../archive/experiments/units/results.csv).

The W2 completion census reached the offline cache budget while compiler
workers were still producing results. Cache-write failures occupied the
worker queue and no further completed rows appeared. Cache capacity now
ends optional cache writes for that controller; real compiler outputs and
raw bytes continue, with atomic replacement of old output links. Compilation
recovery restores the retained compiler, prepared input and completed rows,
then compiles missing rows. A missing prepared-input cache copy uses the
matching retained producer file. Raw interruption and recovery remain under
`results/wk-20261029T024158Z/`; this is an infrastructure repair, not a new
compiler or verifier verdict.

The W6 resume of that same census failed with `cannot read scope input`: retained IR and object paths were symlinks into an evicted node cache. Terminal rows alone therefore did not preserve their inputs. Reusable outputs now keep compressed workspace files (or same-filesystem hard links), and compilation resume rebuilds rows with missing IR/object pairs using the retained compiler. Existing readable links are materialized before reuse. The storage controls remove the cache and retain the actual consumed bytes; see [the W6 recipe](../../../experiments/wk-whole-kernel/w6/config.json) and `results/w6/`. This changes input lifetime, not compiler or verifier admission. The next recovery then exposed an older compile-log archive beside regenerated logs. The bundler now merges the new members, retains the preceding archive and leaves unchanged old members available. Load-only retries reuse completed emitted-unit scope and terminal-write observations; compilation retires them before replacing units. A later dependency-link attempt hit the generic three-minute host deadline while LLVM was still producing diagnostics. Whole-image LLVM links now run to their own decision, and interrupted attempts retain their logs and return to pending.

The [October24 census recovery](../../../experiments/wk-whole-kernel/link-census/20261024T075946Z/analysis.md) retains completed compilation after workspace exhaustion. Its load-preparation intermediates were regenerable; moving cache/build work to capped node scratch permits checkpoint replay. A retry also found the active canonical directory archived: restore borrowed inputs in place and compare their recorded hashes; do not substitute another BTF/image or archive a live consumer’s inputs. Keep compressed results durable, and classify storage stops as infrastructure failures. Retire each worker’s scratch in a finally block and cancel queued work after an unexpected input error instead of draining the whole queue. The C5 compile queue exposed the same problem with cache capacity: worker futures were not inspected until all extraction finished. Its completion callback now records the first exception and stops only that compilation’s readers; completed row files and extraction logs remain available, and ordinary per-function compiler refusals still finish normally ([controls](../../tools/eval/whole_image/test_compile_failure.py)).

The [October21 WK storage repair](../../../archive/experiments/wk-whole-kernel/scratch-storage/analysis.md) follows extraction ENOSPC and a failed Git index write. Generated per-function intermediates now use the existing relocated cache backing; missing backing regenerates scratch from retained inputs. Compressed raw stays reachable under results/, including retained external backing where recorded. Existing ZIP packing preserves published gzip members while removing small-file block overhead, and inactive identical field tables share exact bytes. When evaluation later left less than200MB free, nine inactive derived modules/tables moved to external backing with byte checks and unchanged logical paths; canonical assets stayed borrowed. Source-path block estimates are recorded separately from filesystem-wide free space. The [P address-copy comparison](../../../experiments/p-asm-files/address-copy-writers-20261021/analysis.md) later reached 7.7MB free: four derived image-state JSON tables (126,574,031 logical bytes) moved to backing with exact byte checks and atomic path aliases; KVM traces remain retained and no execution was repeated by this storage move. The CRC proposal and witnessed-fixture runners also accept external work roots for regenerable compiler/guest scratch, while their compressed evidence and checked work archives remain under results/. The [interrupted-receipt repair](../../../archive/experiments/wk-whole-kernel/interrupted-metadata/analysis.md) retains an empty failure record as an explicit incomplete diagnostic; it does not turn missing diagnostics into a body verdict, and result summaries still require successful decoding. Later serialization ENOSPC left completed KVM work in compressed cache/guest archives; recover their numeric triplets and emitted dependency refusals before retrying loads. Restored cached rows also retain their cache flag/key so the existing object/image audit still runs. Register each private-index temporary before copying, so a partial-copy failure cannot skip cleanup. This is batch storage work, not a compiler/verifier fix or a new execution result. The [request-scale CSV](../../../archive/experiments/eval/witnessed-request-scale-20261021/results.csv) records four tool caches (129,712,880 bytes/168 files) relocated at3MB free; the [cohort CSV](../../../archive/experiments/eval/witnessed-tsc-cohort-20261021/results.csv) records93 LLVM pass modules (44,507,256 bytes) relocated later with logical paths retained. At20MB free, the [inode curves](../../../archive/experiments/eval/witnessed-inode-scale-20261021/results.csv) relocate59 inactive generated ELF tools (81,983,664 logical bytes), preserving bytes,modes and path aliases; tools with relative dynamic-library search paths stay in place. Canonical inputs and pending raw remain untouched. The [VM-accounting fixture](../../../archive/experiments/eval/witnessed-vm-stat-20261021/results.csv) extends this repair to38 idle tools from the stopped062848 batch (32,321,088 logical bytes), with path/byte/mode readback; current raw and canonical inputs remain in place. At40MB free during [call-batching evaluation](../../../archive/experiments/eval/witnessed-large-call-scale-20261022/results.csv), five closed compressed WK raw files (1,172,409,020 bytes) moved to permanent external backing after full byte comparisons, with atomic aliases preserving their results/ paths. That backing holds evidence rather than regenerable work; canonical IR/BTF/images stayed borrowed and no execution was repeated.

The [October 19 scheduler loss refresh](../../../archive/experiments/wk-whole-kernel/scheduler-loss-refresh/analysis.md) finds a smaller recurrence: the common runner copied a canonical native-frame IR object into scratch and compressed raw. Canonical durability applies to this component input too. The runner now uses a resolved canonical symlink and its existing content digest, without a raw duplicate; module follow-up does the same through image aliases. Noncanonical derived inputs still retain bytes so producer scratch retirement cannot break their consumers. Image/input, handoff and compilation-cache suites pass 73 controls; none is a new kernel execution. The already-started old-recipe scope records its two copies honestly and retires them after pushed evidence, rather than claiming the fix applied retroactively.

The [October18 file-cost intake](../../../experiments/eval/named-file-costs/analysis.md)
stops before KVM when its producer retires pushed scratch just before intake.
A previously observed path is not a retained input. Preserve the actual small
derived consumer inputs before use;borrow canonical IR/BTF/images in place.
If scratch is gone,rebuild the minimal named source scope rather than waiting
for the producer or claiming an archived payload still exists. The original
FileNotFoundError andsubsequent three-leaf rebuild attempts remain in
`results/wk-named-file-costs-20261018T140548Z/`.

SCH's [file-loop retirement/CSVs](../../../archive/experiments/sch-file-link/global-bounds-20261016/analysis.md)
initially sums `Path.stat().st_blocks` over file paths, following source-unit
aliases and counting their targets again. Its earlier1.69GB core cleanup
description therefore does not measure unique storage or reclaimed space.
The analyses and CSV labels are corrected while original counters remain.
All nine owned build roots are actually absent and224 handoff artifacts remain.
Directory removal, summed file blocks and net filesystem reclamation are
different observations, particularly with shared aliases and concurrent writers.

U's [numeric-writer retirement](../../../archive/experiments/u-imports/image-value-bounds-20261017/analysis.md)
removes its member-checked build and older pushed raw, then its report asserts
on seven `.build/u-*` files mistaken for directories. Persist counters before
removal and count build directories separately from loose logs. The checked
archive recovers the exact build count/bytes, but the older raw total remains
unknown; report only its recorded archive minimum, never an invented total.

Many lanes storing their own images, IR and expanded logs can fill the shared volume and stop unrelated compiler sessions.

## What happened

The [October 14 selected-image interruption/CSV](../../../archive/history/wk-runs/wk-20261014T025937Z-input-retirement.md)
records `.build/p-native-source-prototypes-20261013` retired at 05:39 while
the sole whole-image controller still referenced it. Completed compilation
and at least 10,500 preparations remain, but no KVM verdict joined. Publishing
the provider's analysis does not end a downstream consumer's input lifetime.
The watcher also died while hashing the absent native definition; host
controls now cover missing inputs before setup, during resume and while
watching. Rebuilt image/ELF hashes differ; a ninth control preserves the
resume checkpoint after that refusal. The watcher awaits exact originals, and the scoped BusyBox run
continues independently. Its compressed failure and recovery attempts remain
under `results/wk-20261014T025937Z/`.

The [October 13 joined-checkpoint readback/CSV](../../../archive/history/wk-runs/wk-20261013T184705Z-compile-delta.md)
finds a reporting-order error: the draft described its compilation table
as pushed while the batched publication was queued. Describe byte-identical
CAS sharing and continued raw-byte availability independently of completed
publication. The before/after draft and unchanged count CSV retain that
counterexample; retiring raw still requires the analysis and extracts to
be pushed. No compiler/verifier input or measured verdict changes.

The [coordination runbook](../../../archive/history/before-end-state/coordination.md) records 2026-10-02 disk use reaching 100% and worker starts failing with `No space left on device`. [WK history](../../../archive/history/2026-10-10-wk-whole-kernel-rounds.md) records gzip members bundled into ZIP to reduce filesystem-block overhead, compact history retention and two full raw runs. The current [implementation](../../implementation.md) specifies a shared 125 GB disk and no canonical IR/BTF/image copies.

The 2026-10-01 RNG image link already failed with an LLD bus error when the workspace volume filled. [2fd38cd5](https://github.com/eunomia-bpf/ebpfos/commit/2fd38cd5) and [the RNG live record](../../../archive/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-rng-live-summary.md) distinguish the failed `results/m3-vq-rng-live-20261001/image-build.log` from the successful `image-retry.log`: moving this lane's isolated generated build output to `/tmp` freed workspace space. The subsequent KVM callback run is evidence for that historical native route only. A linker bus error alone does not identify a compiler bug; in this case the report identifies exhausted storage. Today's no-copy/compression policy avoids repeating that failure, while `/tmp` remains unsuitable for the sole durable canonical input or raw evidence.

P's [October 10 build cleanup](../../../experiments/p-asm-files/BATCH.md), with
[path/size CSV](../../../experiments/p-asm-files/build-retirement-20261010.csv),
removed fifteen completed intermediate builds (1,106,710,528 allocated bytes)
after checking active commands. The current WK handoff and source-object build
remain; canonical inputs and raw evidence were untouched. Keeping one current
handoff also avoids retaining every obsolete descriptor image indefinitely.

## Root cause

On 2026-10-10, WK's first P9 population reached 65,993 compressed generated
blobs (13,904,110,757 bytes) midway through 21,322 compile attempts. The shared
125 GB volume had only 5.9 GB free; recompressing a 32-blob sample at gzip level
6 saved just 6.8%. The host filesystem had 573 GB free. WK therefore paused its
sole cache writer, moved only generated compressed blobs to host scratch,
checked source/destination compressed SHA256 equality, and resumed the same
batch through a directory symlink. The final transfer count and timing are in
`results/wk-20261010T001808Z/cache-backing-move.json.gz`. No canonical asset was
copied. A regression control covers missing scratch outputs becoming compile
or extraction misses while retained raw verdict evidence remains readable.

This learned trade-off concerns rebuildable experiment outputs: host scratch
relieves workspace pressure but may disappear with the container. Authoritative
compressed measurement evidence remains on the workspace volume; missing cache
blobs trigger recomputation rather than admission or a cached rejection. The [RT pinned-page test](../../../archive/experiments/rt-live/pipe-pinned-pages-views-20261021/analysis.md) hit the same limit during guest staging: its command receipt was empty and no completed guest output or exit status survived. Moving only regenerable guest staging to `/var/tmp` let the same test continue; retain the incomplete record and keep compressed evidence on the workspace.

Inference: redundant canonical artifacts, expanded raw output and large numbers of compressed tiny files all contributed; no per-lane disk attribution is inferred without an inventory.

The later [data retirement continuation](../../../archive/history/data/RETIREMENT.md) found
another source of retained output: the data cleanup selected directories and
tar archives but skipped standalone historical logs and JSON reports. Their
analyses and extracts were already pushed and they had aged beyond the
retention window. The cleanup now includes standalone report formats, using
the same publication, age and active-use checks. The linked retirement CSV
records those removals and the documented reasons for retaining other raw.
No canonical inputs or active WK output were touched.

The October 29 A3 preparation repeated this problem: independent ABI repair
stages retained about 80 GB under `/workspaces/aotall-inputs`, leaving the
shared volume at 99% usage and stopping other lanes' writes. The operator
required immediate retirement of superseded builds. Active inputs first
retained their referenced files with hard links; old preparations and kernel
images were then removed, with stage extracts and deletion records retained
in [the A3 cleanup CSV](../../../experiments/aot/a3/cleanup.csv). The first
completed cleanup left 69 GB free (81% usage), and retained about 16 GB of
active inputs and source. Reuse one build directory per variant and retire
each preparation when its successor is ready; archiving every superseded
expanded build only postpones the capacity problem.

## Options and trade-offs

Keeping everything expanded eases inspection but consumes capacity. Per-run canonical copies improve local convenience while multiplying the largest assets. Reusing durable originals and compressing completed output costs archive/read effort, preserves raw evidence and avoids verifier/runtime changes. Keeping compact historical tables while limiting full raw runs trades deep old diagnostics for reliable ongoing work; cited unavailable artifacts must remain honestly identified. The [October20 retirement-order repair](../../../experiments/wk-whole-kernel/published-retirement/analysis.md) mistakenly kept generated units, objects and load-objects as durable inputs; preserving those trees materialized cached links on the shared volume. The normal retirement order removes completed output trees first, then preserves only consumed inputs and tools. Its corrected keep set retains both measured compilers and admitted-source archives; no compiler/verifier result changed.

## Decision and rule location

[Implementation disk policy](../../implementation.md) owns no-copy/compression; The October 15 operator instruction supersedes the historical two-raw-run window: after analysis and CSV push, retire published raw outputs and build scratch; keep inputs read by active runs.

## Notice it early

Check free space and largest owned outputs before expensive work. Compress or prune only completed owned artifacts; do not delete another lane’s active files.

The [October16 WK scoped-payload retirement](../../../archive/history/wk-runs/wk-sched-compiler-refresh-20261016T051102Z/payload-retirement.md)
finds another recurrence after generated units and build tools have retired:
six older scopes still retain1,035,251,712 allocated bytes in30 compressed
source bundles, compiler/linker diagnostics, KVM payloads and completed
diagnostic folders. Their complete current analyses and CSVs match the pushed
versions before deletion, and active commands/open files reference none of
those roots. The [path/byte extract](../../../archive/history/wk-runs/wk-sched-compiler-refresh-20261016T051102Z/payload-retirement.csv)
records actual removal. Keep the latest active/baseline scopes and shared
image providers; preserve comparison and registration metadata, and state
that retired deep raw replay is unavailable. Compressing these already packed
payloads again would not address their retained lifetime.

The [October 14 completed BusyBox bitcode retirement/CSV](../../../archive/history/wk-runs/wk-busybox-bitcode-retirement-20261014T0958Z.md)
first stops before deletion because current report bytes no longer match an
older pushed retirement receipt. The original six changed extracts all match
pushed commit `b5feae9ce`; later diagnostic re-normalization changed their
current versions. Historical publication can be checked against that pushed
commit without treating the new report as byte-identical to the old one.
After confirming both completed scopes' original publication and inactive
generated inputs, eight rebuildable bitcode files and 3,538 generated native
declaration subsets are retired; active inputs,
compiler tools, compressed verdicts and canonical assets remain. The failed
check and final receipt are compressed under the cited active run's
`disk-retirement/` directory. No compiler or verifier verdict changes.


The [October 14 WK complete-build retirement/CSV](../../../archive/history/wk-runs/wk-build-retirement-20261014T2057Z.md)
removes twelve inactive trees and replaces two old input trees with minimal
compatibility aliases, retaining only two real build workspaces. Publishing a
scoped result had retired generated units while leaving compiler executables
and snapshots behind; the publisher now compresses observer logs and retires
the complete scoped tree after exact result publication. The shared inventory
reader still serves ten queued checks, and the active guest still serves the
full run. Same-inode hard links followed by `renameat2(RENAME_EXCHANGE)` preserve
those paths atomically while deleting obsolete payload. Thirty-one host controls
pass, including publication waits and linked-input survival; compressed live
readback records unchanged files and continuing controllers. Neither cleanup
nor those host controls adds a KVM verdict.

## Related lessons

[canonical inputs tmp](../../../archive/lessons/canonical-inputs-tmp.md), [duplicate image batches](duplicate-image-batches.md), [stale output files](../../../archive/lessons/stale-output-files.md).

## Compressed archive verification, 2026-10-11

The [SC read-stage check/CSV](../../../archive/experiments/sc-static-calls/CPU-READ-STAGE-20261011.md)
first enumerated a gzip tar and extracted members in manifest order; that
random-access integrity scan was interrupted without a verdict. Iterating
`tarfile` in `r|gz` mode verified all 3,499 files and two links in 1.702 seconds
in one pass. The old attempt and streaming observation are retained in
`results/sc-cpu-read-effects-20261011.tar.gz`. Compressed evidence can be
checked sequentially against the same hashes without repeated decompression;
raw retirement still waits for pushed analysis/CSV and complete verification.


## Expanded failed-build retirement, 2026-10-11

The [WK setup recovery analysis/CSV](../../../archive/history/wk-runs/wk-20261011T114649Z-source-input-recovery.md) verifies expanded artifacts from 17 abandoned attempts against compressed raw before retirement. Its first assertion mistakenly treated `build/abi.so.gz` as an executable; that member is the build command log. `compiler/abi.so.gz` holds the actual executable, and matches the expanded file. The failed assertion stopped before publication or deletion; a retained minimal host control reproduces both outcomes. Preserve unfinished tools and generated listings separately when the normal snapshot was not reached. All failed-attempt analyses and the inventory are pushed before removal; active run inputs remain. This concerns host artifact retention, with no compiler or verifier verdict change.

The [older WK setup retention analysis/CSV](../../../archive/history/wk-runs/wk-20261011T145603Z-abandoned-setups-retention.md) finds seven additional October 10 abandoned setup roots without per-attempt analyses. Their 194 generated host tools occupy 105,113,168 expanded bytes; actual compressed executable snapshots occupy 42,069,228 bytes. Each root now receives its own analysis/CSV before any expanded build payload is retired. One retained command fails on undeclared `liftLocalMemoryBitUpdate`; the other six stopping exceptions are unavailable, so zero-exit build logs are not promoted to completed compilation or KVM evidence. Raw `inventory.json.gz` and the executed control under `results/wk-20261011T145603Z/abandoned-setups-retention/` distinguish executable snapshots from command logs and active inputs from abandoned tools. Missing full-run metadata does not remove the execution-evidence publication obligation. After publication in `4ff52f333`, the retained retirement control rechecks those executable copies and removes all seven expanded build directories (105,566,208 allocated bytes); compressed raw remains. Deleted allocation is reported separately from the storage added for compressed snapshots.

P's [build retirement extract](../../../experiments/p-asm-files/build-retirement-20261011.csv)
records four superseded build directories and 306,233,344 reclaimed allocated
bytes. An initial archive-presence assertion stopped before deletion: the
string-port raw archive had already been retired, while its published CSV and
canonical source objects remained. The corrected housekeeping preserves all
published extracts and the three remaining raw archives; the recorded false
`raw_present` value identifies the unavailable old archive honestly. No active
WK input, authored source, compiler run or verifier verdict changes.

### Finish compression before checking or replacing an archive

The [SC pointer-freeze repair/CSV](../../../archive/experiments/sc-static-calls/POINTER-FREEZES-20261011.md)
retains an archive-check recurrence: its first gzip reader overlapped a rewrite
and reported EOF. Expanded evidence remained intact. Final compression and
streaming member-hash verification run sequentially; the raw directory is
removed only after the analysis and extract are pushed. Random member seeks
also repeatedly decompress a gzip stream; a single streaming pass checks the
same hashes. Raw `results/sc-pointer-freeze-20261011.tar.gz` retains the
failure account and `verify_archive.py`.

## Inactive scoped intermediates, 2026-10-12

The [October 14 scoped BusyBox lifecycle repair/CSV](../../../archive/history/wk-runs/wk-busybox-open-scoped-20261014-retirement.md)
finds the same incomplete cleanup in the new result publisher: it exported
analysis/extracts but never retired generated units or load objects. Four
host controls cover deferred or mismatching publication, exact pushed
evidence, missing audit and shared-cache symlinks. The waiting observer now
retires only generated raw/build unit directories after publication, keeping
compressed verdicts, diagnostics and cache backing. The active inventory
retains 3,080 files and 492,744,797 apparent bytes; those include cache
references and do not predict reclaimed allocation. No live directory was
deleted while the scoped result was pending. Raw controls, inventory and
observer refresh are under `results/wk-busybox-open-scope-20261014/`.

The [TRAP family/CSV](../../../experiments/p-asm-files/trap-cluster-20261012.md)
repeats the random-seek trap: its first archive verification was interrupted.
One streamed traversal verifies all 3,477 file hashes before deleting raw,
after the analysis and CSV push. The adjacent compressed diagnostic records
both attempts; no compiler or guest is rerun for this correction.

The [old hub-build inventory/CSV](../../../archive/history/wk-runs/wk-20261012T032234Z-old-hub-build-retention.md) finds eight disposable directories from one completed scope and one abandoned receipt-failure scope, totaling 1,033,089,024 allocated file bytes. Their analyses/CSVs and compressed per-function tables are already published, but expanded derived modules and tools remain. The recorded retirement preserves the small tools/source snapshots (20,808,107 compressed bytes), without following kernel symlinks or copying canonical inputs; archive/inactivity checks and pushed inventory precede removal of all eight directories. Keep the failed scope’s failure status and raw triplets. A published result or failure alone does not establish that its cleanup completed; this is disk retention, with zero new compiler or KVM calls.

The [superseded WK Kbuild inventory/CSV](../../../archive/history/wk-runs/wk-20261012T032234Z-kbuild-intermediate-retention.md) identifies a further 16,807 generated object, archive, command and temporary-link files (2,488,954,880 allocated bytes) in five older builds. Retiring load objects alone leaves Kbuild intermediates behind. Restrict cleanup to inactive owned intermediates, with pushed inventory first, and retain images/BTF, configurations, maps, source headers and companion libraries in place. Asset readbacks distinguish disposable build output from inputs still needed for replay; no canonical image or BTF copy is made.

The first validation stopped before deletion because two inventoried roots disappeared concurrently. Its [same retention record](../../../archive/history/wk-runs/wk-20261012T032234Z-kbuild-intermediate-retention.md) separates those absent roots from the three actually processed: 10,085 files and 1,493,782,528 allocated bytes removed, with retained-asset hashes unchanged. Recheck the live inventory in the shared checkout and attribute only removals actually performed.

The October 12 [build-tree retention rule](../user-instruction.md#2026-10-12-wk-kernel-image-build-retention) -- recorded there as coordinator lane policy, not an operator utterance (see the note in that section) -- makes older generated kernel images disposable once a newer image is verified. The [WK build-tree retention record/CSV](../../../archive/history/wk-runs/wk-20261012T032234Z-kernel-build-retention.md) therefore goes beyond intermediate-only cleanup: it retires the inactive `abcf8e9b6` tree (2,005,397,504 allocated bytes) after pushed inventory, retains exactly two newer verified trees with unchanged asset hashes, and keeps the compressed build evidence and committed kernel pin. Check active users immediately before removal; a historical image pathname in a published result does not require retaining its entire rebuildable tree forever. Canonical inputs remain separate and are never copied.

## Unconsumed historical arrays and cache records, 2026-10-12

The [WK retirement inventory/CSV](../../../archive/history/wk-runs/wk-20261012T082200Z-disk-retention.md) measures 1,640,717 compressed cache record files occupying 7,452,229,632 allocated workspace bytes, plus a 4,407,304,192-byte historical comparison archive. The delta reader consumes only function names and compiled/admitted/closure flags, while the old archive retains large dependency arrays. Compact historical rows to those consumed fields; raw verification logs remain in content-addressed verdict records. Legacy key migration additionally reads the compressed origin serial command for CPU/RAM settings. Current queued replay/kernel transitions still consume their compiler snapshot and audit, so preserve the controller's boundary inputs. Fourteen host controls cover publication failure, named delta survival, legacy settings, and missing scratch records becoming misses followed by real recomputation. These are retention diagnostics, with no admission gain. The inventory describes planned reclamation; its later outcome records actual removals.

The actual historical rewrite retains 25 runs in 30,984,099 bytes rather than 4,406,600,883 bytes. One missing adjacent historical record is recovered and pushed before replacement. Sixteen final host controls also cover the queued boundary: retain its consumed snapshot and diagnostic fields, rather than protecting every raw file. The first 64 record shards move with checksum comparison and sub-second final-sync pauses; workspace usage reaches 84.66% while the full batch continues. The origin migration reads only the QEMU command line, so published serial tails are disposable too. Actual retirement and per-shard data are recorded in the linked analysis/CSVs.

Completed hub scopes have the same redundancy: later board updates read `result.json.gz`/`hub-comparison.json.gz`, not the old expanded or compressed per-function logs. After the existing analysis/CSV publication succeeds, retain those consumed results and legacy QEMU command lines and discard unused payloads. A focused control preserves subsequent comparison fields and recorded guest settings; the 26-check suite also retains publication-failure and active/boundary protections. The linked outcome CSV records the 128-shard checkpoint and local-history named-set equality. Shared-volume writes briefly exceed the first checkpoint, so reserve headroom rather than claiming an indefinite bound from one disk reading.

The active wave's compressed `compiler-checkpoint.py.gz` imports `report`, which imports `retention` before the new disk policy lands. Editing a stateless dependency on disk does not update that live module. Refresh retention at the existing joined-report boundary alongside evidence; the current run then consumes the new cleanup without restarting workers or guests. The retained checkpoint source and current reporter source provide the import/refresh evidence; the existing failed-audit control continues to preserve unverified raw. The 20 published scopes subsequently shrink by 138,440,704 allocated bytes to 176,128 consumed bytes.

### Suspend does not close a cache writer's file

The [write-open control CSV](../../../archive/history/wk-runs/wk-20261012T082200Z-write-open-control.csv) reproduces an additional migration trap in the real `Cache.atomic`: a writer stopped with its temporary ZIP open still owns the old inode after the shard pathname moves. Its later rename can publish the incomplete copied temporary file. Merely suspending groups and comparing current bytes is insufficient. The negative host arm reads `File is not a zip file`; waiting for the writer to close preserves the positive arm. Inspect write-open descriptors while cache writers are stopped, resume/retry busy shards, then sync and switch stable contents. This migration control adds no compiler or verifier check. Preserve and audit already-migrated recent records; report actual findings rather than assuming corruption occurred. Raw control source/results and the interrupted migration are retained under the linked WK retirement root.

The active raw root also duplicates generated CAS inputs: 18,440 immutable unit files and 18,440 objects. The [cache-link extract](../../../archive/history/wk-runs/wk-20261012T082200Z-active-cache-links.csv) records 6,704,369,664 allocated bytes released without copying any canonical asset. Unit gzip wrappers differ from existing blobs; compare decoded bytes, not gzip envelopes, before replacing files with links. Every decoded input is compared, all matching blobs exist, and existing read descriptors remain valid while later readers use the same pathname and bytes. The live cache lease prevents collection during preparation. This retains actual consumed inputs while removing duplicate workspace allocation; compiler/verifier identities and verdicts do not change. Shared usage falls below 80% with the full batch still preparing real loads.

The [hub cleanup import repair/CSV](../../../archive/history/wk-runs/wk-20261012T082200Z-hub-retention-import.md) records a publication-boundary recurrence: the scoped compiler installs frozen siblings on `sys.path`, so a later cleanup import resolves an older `retention.py` without `retire_published_payload`. Actual checks publish their results before this ImportError; it is not a compiler or verifier failure. Load the live controller's cleanup policy by its explicit file path under a separate module name, preserving frozen measurement imports. A host control places a stale module and failing frozen file on the normal import path and verifies that only unused published payloads retire; 22 focused controls pass. The full batch remains running.

The [next-wave automatic input reuse/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-input-link-controls.md) moves that manual reclamation to the published, joined compiler checkpoint. The initial policy waited for the joined boundary to avoid exposing CAS blobs to possible later output writes. Wait for an established immutable-input boundary and successful analysis/CSV push; compare decoded bytes because gzip wrappers can differ, retain originals for missing/invalid blobs, and report net allocation after symlinks. Thirty-six host controls preserve open readers, publication failure, byte equality and outcome extraction. The current wave's actual linking remains pending until compilation joins; no saved-space or verifier gain is inferred from the controls.

The [older WK image retirement inventory/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-older-image-retirement.md) finds another inactive 2.01 GB build tree while the active compilation drives disk use back to 84%. The image-count limit is a maximum, not a reason to retain an unused older tree: a published newer-image KVM check and no active or queued references permit retiring it after the inventory is pushed. The initial joined-input hook waited for all compilation; the later terminal-row boundary below permits earlier selected reuse.

The [terminal-row input reuse controls/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-terminal-input-links.md) establishes an earlier boundary in the active compiler: per-function output writes and CAS saves finish before the terminal row appears, and the later compiled-call join reads unit/object files without rewriting them. A complete emitted row with matching ID and both outputs present permits selected reuse after its inventory/extract is pushed; incomplete, failed, mismatched and unpaired rows remain untouched. Thirty-seven host controls pass. This refines the initial whole-join wait without changing compilation or claiming a KVM result; the observed 6,588 paired completed rows hold 2.17 GB of duplicate allocation. After the inventory was pushed, all 13,176 paths reused equal existing blobs with zero missing/invalid entries; decoded readbacks pass for every link and net reclaimed allocation is 2,117,443,584 bytes. The full compiler keeps advancing; disk returns to 82%.

The same [terminal-row retention record/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-terminal-input-links.md) captures a second disjoint subset after disk returns to 84%: 5,036 completed emitted rows, 10,072 validated links, no missing/invalid blobs and 2,288,910,336 net reclaimed bytes. Both subsets total 4,406,353,920 bytes with compilation uninterrupted. A one-time reclamation does not bound later output growth; reuse each published immutable subset while leaving unfinished outputs separate.

The [completed hub-build retirement/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-scoped-build-retirement.md) finds a further 517,824,512 allocated bytes left when remote `commit_refs` rejection stops publication before private-build cleanup. Later successful publication and raw retirement do not establish that this separate build was removed. Check the live directory and process references; publish its inventory before removal, retaining consumed compressed results and P9 receipts. This recurrence adds no compiler or verifier result.

The [superseded preparation-build inventory/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-superseded-preparation-retirement.md) finds 338,460,672 further allocated bytes in two incomplete preparations: one failed tool build, one superseded descriptor preparation. Successful later full runs do not remove these old private builds. Their pushed failure/supersession records and inactive process references permit deleting generated build payload while retaining compressed failure records; neither old preparation gains completed-verifier status.

The [unused extracted-source inventory/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-image-source-retirement.md) distinguishes an active verifier image from its unconsumed build-source copies. Three generated source directories match every committed-pin blob yet occupy 1.33 GB; the runner reads the retained image/ELF/configuration/library instead. After pushed inventory and inactivity checks, source copies can retire without changing that verified guest. Rebuilding the partial tree requires re-extracting the omitted directories from the recorded pin before Kbuild; retain tools/headers and all currently consumed assets. The [follow-up inventory/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-image-build-minimal-retention.md) selects another 966,709,248 bytes of unused extracted source and generated native intermediates while retaining all image/source tools, generated image headers and the exact image/ELF/configuration/library. Each extracted source still matches the committed pin; an active image does not require every rebuildable native intermediate to stay allocated. The [queued-guest inventory/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-queued-guest-source-retirement.md) applies the same retention to three unconsumed source copies beside the already verified SC image selected for WK’s next boundary: 1.33 GB, all committed-pin blobs matched and consumed assets retained. Source re-extraction is required only for later Kbuild, not for the queued verification handoff.

The [completed load-input inventory/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-prepared-input-links.md) extends duplicate-allocation reuse to prepared ELF inputs: 9,864 compressed load objects occupy 988,401,664 bytes already held in equal P9 blobs. The frozen preparer submits unique IDs, closes successful outputs before retiring temporary folders, and retries only failures. Published selection plus closed files, absent work folders and decoded-byte equality permits sharing the existing compressed blob while retaining each consumed object path. Preserve the live cache lease; changed/active/missing inputs remain separate, and no verifier result follows from storage reuse.

The [second completed-load selection/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-prepared-input-links-2.md) finds another 6,245 duplicate objects (615,436,288 allocated bytes) during continuing preparation. It excludes two open outputs and the first 9,864 shared inputs. The [third subset/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-prepared-input-links-3.md) finds another 1,275 completed objects (154,005,504 allocated bytes), excluding the 16,109 previous links. The [joined final subset/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-prepared-input-links-final.md) covers the remaining 1,420 prepared objects (105,041,920 allocated bytes), with no open output or active preparation folder selected. Repeat published immutable subsets as output grows; preserve each earlier outcome and leave unfinished files alone.

The [remaining queued-source inventory/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-queued-guest-remaining-source.md) checks all remaining extracted source subdirectories except tools against the committed pin, with no active references, and retains every native image file and companion library. A queued complete guest consumes its finished assets; source restoration is a later Kbuild requirement.

The [queued native-intermediate inventory/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-queued-native-intermediates.md) finds another 486,068,224 allocated bytes after source retirement: generated objects, archives and temporary native links. Retain tools, headers and the actual image/ELF/configuration/library; source-copy retirement alone does not eliminate unused native build output.

The [prepared-blob publication controls/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-prepared-blob-publication-controls.md) prevent the same prepared-ELF duplicates from recurring in new processes: validate the existing compressed blob, then atomically replace the output path with a link. Replacing a changed ELF by writing through an earlier link would mutate the old CAS blob. The changed-callee/open-reader and damaged-blob controls protect that boundary; mutable compiler unit outputs remain separate, and the active frozen controller is not restarted.

The [inactive GS driver-copy inventory/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-inactive-gs-driver-copies.md) identifies another 3,560,046,592 bytes across three older experiment source trees. Only driver copies matching every committed-pin blob are selected; private source edits, tools/headers and complete images remain. Recheck source users before removal and document driver restoration before later Kbuild. A verified image does not require these unconsumed rebuildable copies to remain allocated.

The [inactive GS native-intermediate inventory/CSV](../../../archive/history/wk-runs/wk-20261012T115821Z-inactive-gs-native-intermediates.md) finds another 1,460,592,640 allocated bytes after those source copies retire. Native objects and temporary links still occupy space even when their finished images are retained. Check the whole experiment trees for active users, preserve images, tools, libraries, generated headers and private sources, then remove only captured generated output after publication. Restoring the previously omitted drivers remains a prerequisite for later Kbuild; driver-only equality does not identify the complete private source tree.

The [remaining inactive GS source inventory/CSV](../../../archive/history/wk-runs/wk-inactive-gs-source-retention-20261012.md) selects another 1,147,674,624 bytes only where each captured file/link matches its committed-pin blob. A private `bpf_jit_comp.c` mismatch remains, together with headers, tools, kernel-specific sources and finished images. Restore removed matching paths from the recorded pin while merging retained private files; whole-directory extraction can overwrite the very edit this selection preserves. Source-copy equality identifies only the selected paths. The [older V source-copy retirement/CSV](../../../archive/history/wk-runs/wk-old-buffer-source-retention-20261012.md) applies that same selection to another 948,219,904 bytes while keeping its finished image, kernel-specific code, tools and headers.

The [further source retirement/CSV](../../../archive/history/wk-runs/wk-more-inactive-source-retention-20261012.md), [older nonnull source retirement/CSV](../../../archive/history/wk-runs/wk-old-nonnull-source-retention-20261012.md), [unused native outputs/CSV](../../../archive/history/wk-runs/wk-unused-native-intermediates-20261012.md) and [subsequent native outputs/CSV](../../../archive/history/wk-runs/wk-additional-native-intermediates-20261012.md) reclaim 4,318,298,112 additional allocated bytes after their inventories are pushed. Immediate references, selected metadata and retained hashes pass. An image-only guest can continue while its unconsumed source subtree retires; generated image outputs wait until the whole image tree is idle. Shared writes leave usage near 86%, so these completed removals alone do not establish the below-85% target.

The [idle experimental native-output record/CSV](../../../archive/history/wk-runs/wk-idle-native-output-retention-20261012.md) removes another 1,610,829,824 allocated bytes from three inactive trees after inventory publication. All nine retained image/ELF/configuration hashes stay unchanged, but shared writes leave usage at 85.28%. The [current terminal-input inventory/CSV](../../../archive/history/wk-runs/wk-20261012T163930Z-terminal-input-links.md) therefore applies the previously established per-row immutable boundary again; after inventory publication, all 34,748 selected paths share equal existing compressed CAS blobs with no missing/invalid entries and every decoded content-address readback passing. Net reclaimed allocation is 6,329,044,992 bytes, independently checked from captured allocation minus retained link allocation. Disk measures 81.42%; compilation continues without an added compiler or KVM call.

The [native-set accounting host controls/CSV](../../../archive/history/wk-runs/wk-native-set-accounting-20261012.md) expose a reporting-test recurrence: `prune` already retires the archived baseline before the test’s explicit `shutil.rmtree`, producing `FileNotFoundError`. Preserve the exact archived gain/loss checks while removing the leftover raw directory only if it still exists. The corrected 89 reporting controls pass (97 including guest-transition controls); a compact comparison archive does not imply that the raw baseline directory survives.

The [native-wave terminal input sharing/CSV](../../../archive/history/wk-runs/wk-20261012T212637Z-terminal-input-links.md)
records an accounting failure after all 5,230 paths were shared and their decoded
contents checked: captured allocation minus later link allocation differed from
the helper's operation counter. The counter was not saved before the assertion,
and the discrepancy's cause remains unestablished. A second complete readback
confirms every shared input. Report the captured 591,933,440-byte snapshot
difference and current disk use separately, without claiming exact reclamation;
retain operation counters before later diagnostic assertions. This storage
accounting failure supplies no compiler or verifier rejection.

The [additional native-wave input audit](../../../archive/history/wk-runs/wk-20261012T212637Z-terminal-input-links-2.md)
saves the actual helper counter before diagnostics: 3,912 shared inputs pass
decoded readback; its 778,276,864-byte operation counter differs from the
captured-minus-retained snapshot by 139,264 bytes, with cause still unestablished.
The [producer/restoration repair and host controls](../../../archive/history/wk-runs/wk-compiler-input-sharing-20261012.md)
therefore also avoids recurring duplicate allocations in future processes:
publish finished units/objects as atomic links to the existing validated P9
blobs, keeping raw paths and the live lease. Fifty-five controls preserve
changed-output isolation, open readers and damaged-blob fallback. The active
frozen controller adopts that producer change only after its completed boundary.

The [active-wave retention watcher and controls](../../../archive/history/wk-runs/wk-terminal-retention-watch-20261012.md)
address continued duplicate growth before that boundary: manual shared subsets
do not keep disk below target throughout a long frozen run. Five host controls
preserve publication-before-sharing, raw-after-outcome publication and concurrent
checkpoint sharing. The watcher processes only terminal outputs and stops at
the current completed audit; future producers use their validated P9 links.

The [batched retention publisher controls/CSV](../../../archive/history/wk-runs/wk-retention-publication-batching-20261012.md)
record a recurrence in the active-wave watcher: publishing inventory and outcome
for every 30-second collection flooded shared git history and contended for the
index. Collect compressed readbacks in one phase while validated CAS sharing
continues; publish one phase analysis/CSV and commit, with completed retention
publications at least fifteen minutes apart. Persist the cooldown across restart,
retain all unpublished phase raw, and retry an already committed phase's failed
push without creating another commit. Eight host controls exercise these paths;
consumed input bytes remain available throughout collection.

The [inactive rebuildable phase/CSV](../../../archive/history/wk-runs/wk-inactive-rebuildable-retention-20261012.md)
finds 1,240,440,832 allocated bytes in driver headers left after prior source
retirement, plus 436,043,776 bytes of unused native intermediates. A source
subtree's size alone does not show which kinds remain. These inactive driver
headers match their committed pins byte-for-byte and have no current users;
remove them while preserving finished images, actual dependencies and private
files. Restore selected headers as well as previously omitted C source before
Kbuild, merging retained edits. Both mutation inventories and actual counters
publish in one phase; the retained 13 artifact hashes pass and disk measures
84.78%, without attributing later shared-volume changes solely to this cleanup.

## Host scratch also needs a size bound, 2026-10-13

The [live bounded-cache collection/CSV](../../../archive/history/wk-runs/wk-cache-gc-20261013.md)
finds 490.97 GB of generated cache allocation on the node root filesystem;
moving output off the PVC did not bound it. A 200 GB LRU collector protects
every results/build blob link and active-use journal. The frozen controller
additionally retains its manifest and newer/read receipts without restart.
It reclaims 300,978,540,544 allocated bytes; root free space reaches 355.65 GB.
Removed-output records miss normally, and retained analysis payloads become
ordinary PVC files before scratch can disappear. Host controls expose another
trap: reading a watched directory can generate its own access event. Scan new
directories only on creation/rename, retain files published before installing
their watch, and stop further deletion on activity-queue overflow. Failed
controls and the real collection are compressed under
`results/wk-cache-gc-20261013/`; eighty final controls pass.

## Retired raw was still a batch input, 2026-10-13

WK `212637` finished 148 KVM batches and eight individual missing-record
retries, then reporting failed because the historical
`results/m2-closure-census-20261006.tar.gz` was absent. The watcher started
three unnecessary fresh preparations, which also found the historical
assembly census/ELF archives absent. Published historical counts did not
replace the source annotations or original ELF still consumed by these tools.

The [completed run analysis/CSV](../../../archive/history/wk-runs/wk-20261012T212637Z.md)
retains that interruption and the saved-log recovery. Recompute only the
read-only idiom diagnostic from canonical IR; retain compact diagnostic CSV
parts on the PVC. Distinguish unavailable annotations from observed empty
sets. A report-only resume reparses the existing KVM triplets and audits them,
without recompiling bodies or issuing more loads; post-KVM failures queue
that recovery instead of another full batch. Native auxiliary declarations
must survive recovery even though they have no compiled row files. Retain
compiler-consumed historical input separately from disposable experiment raw;
missing original machine bytes remain an input blocker, never substituted
bytes or an admission claim.

The [input recovery/CSV](../../../archive/history/wk-runs/wk-input-recovery-20261013.md)
subsequently recovers all 497 consumed census records and 139 candidates from
the already committed data extracts. The ELF was not lost: the canonical
boot image's XZ payload decompresses in memory to the exact recorded
`6fd788c71982` ELF, 15,047,632 bytes. Reading the larger neighboring build
images found no match; the original census had used an extracted boot payload.
Read that payload directly without a disk copy, and retain consumed metadata
as a committed CSV. The unchanged C++ rebind checks 29 restored source objects
and reports 66 matched functions. An unsized source row remains unsized;
secondary historical candidate flags are not new matches. This repair creates
no replacement bodies or new verifier verdicts. The sole controller can now
continue on its already selected image; no canonical input changed.

## Live thin-archive members survived only by name, 2026-10-14

The [promoted-field image check/CSVs](../../../experiments/p-asm-files/native-field-projections-20261015.md)
repeats the moved-member trap: updating a relocated thin archive still tries
its old absolute member path. Recreating the generated archive resolves it;
`results/p-native-field-projections-20261015/moved-archive-machine-archive.log.gz`
retains the failure. The preceding wrong output-directory attempt also remains;
the previous queued image's four retained inputs are unchanged.

The [BusyBox binding-target bulk/CSV](../../../experiments/p-asm-files/binding-target-bulk-20261014.md)
reuses a live image archive after cleanup deleted `v-container-kernel-check`:
1,039 transitive object references are dangling. A pushed old analysis does
not make those members disposable while a live thin archive consumes them.
Retained original base objects recover the missing Linux inputs; 17 consumers
of a changed verifier header are rebuilt, keeping the current verifier/BTF
objects. The first failure and complete path census remain compressed in
`results/p-binding-target-bulk-20261014/`; the final registration boot passes.
Rebuilt inputs live under the durable workspace image directory. Moving a
member also requires building a fresh thin archive: updating the old archive
first dereferences its now-missing member names. Neither step copies canonical
IR/BTF/images or changes a verifier rule or budget.

The [original-source boundary retention/CSVs](../../../experiments/p-asm-files/native-body-retention-20261014.md)
repeats this trap: the live 1,524-ID image's thin archive consumes the deleted
`sc-global-scalar-20261013/kernel-objects/verifier.o`; its old raw archive has
also been retired. The other archive members are present. Rebuild this one
checker from the current pinned source (`7af5260561fe45c691062d9cf0e7e7d908318614cc5c496e467657cdaf83345b`),
whose recorded source identity matches, retaining current rules and budgets;
never substitute the old base verifier. The replacement is durable under
`.build/p-native-body-retention-20261014/objects/`. Missing-member census and
compile command/output remain compressed in the cited raw directory.

The [argument-count native ABI bulk/CSVs](../../../experiments/p-asm-files/native-count-bulk-20261014.md)
then catches a different thin-archive selection ambiguity: replacement suffix
`kernel/signal.o` matches both `arch/x86/kernel/signal.o` and the retained
ordinary `kernel/signal.o`. The relinker refuses before linking rather than
choosing an object. Pass the exact retained absolute member paths for the
whole ten-module group; the existing unique-match check then succeeds. Both
attempts remain in `results/p-native-count-bulk-20261014/`. No guard is removed,
canonical inputs are reused in place, and every original body stays unchanged.

2026-10-14 recurrence: the ABI regression relinker borrows generated member
paths directly in its thin archive. Before handoff, move those **generated
outputs** to `.build` and rewrite only that owned archive’s references;
canonical members stay in place. An initial rename across `/tmp` and the
workspace fails `EXDEV`; a cross-filesystem move of the generated outputs
repairs it. Compressed relocation evidence and the unchanged1,086-function
member audit are in `results/p-regression-native-20261014/`, cited by the
[recovery/CSVs](../../../experiments/p-asm-files/native-unused-formals-20261014.md).
The image hash and registration result stay unchanged.

2026-10-14 source-frontier recurrence: suffix `mm/mmap.o` matches both
`arch/x86/mm/mmap.o` and `mm/mmap.o` in the borrowed thin archive. The selection
refuses before linking, then chooses the exact canonical or retained member
path. Evidence: `results/p-native-source-frontier-20261014/remaining.json.gz`
and the [bulk handoff/CSVs](../../../experiments/p-asm-files/native-source-frontier-20261014.md).
Generated source objects remain in `.build`; no canonical object is copied.

## Cumulative claims contended with live producers, 2026-10-14

The [claim-merge repair and CSV](../../../archive/history/wk-runs/wk-cache-claim-merge-20261014.md)
record both whole-image workers waiting on the collector’s exclusive `gc.lock`,
with a 936.16-second completed sweep and 208,728 protected keys. The collector
re-merged its cumulative journal set before every deletion. Share the protection
set and append newly read complete claims; retain the same deletion lock,
active-owner checks and linked-input protection. The legacy run’s completed
manifest already excludes it, so a legacy argument alone does not prove active
legacy retention. Forty-seven host controls pass, including a claim arriving
after inventory; a 1,000-file host fixture preserves the same live bytes and
998 deletions while changing 1.73 seconds to 0.19 seconds. This is host retention
evidence, not a compiler/verifier gain or isolated timing of the full sweep.
Refresh the collector only after pushing the repair; current compiler/image
inputs and budgets remain fixed. Raw is compressed inside the active full run’s
`cache-gc-contention/` directory, cited by the linked analysis.

The [split record ABI image/CSVs](../../../experiments/p-asm-files/native-record-abi-20261014.md)
find40 missing members in the previous live thin archive, plus its retired
pahole executable. Rebuild the same1.31 tool and link the existing complete
native machine object in place with only new wrapper/registration objects.
Linux final link, complete5,594 old BTF-graph comparisons and KVM registration
(5,594+1, both return0) validate that continuation; no canonical data copy or
original-body rewrite. Compressed `missing-native-members.json.gz` and final
commands remain under `results/p-native-record-abi-20261014/`.

P's [published-build retirement/CSVs](../../../experiments/p-asm-files/build-retirement-20261014.md)
reduces19 build trees to2 while ten WK queues still need their images. Preserve
only the four consumed files via same-filesystem links, atomically exchange
the old build root for its WK input alias, then remove intermediates. Actual
queued paths and hashes stay valid; no image/IR/BTF bytes copied or raw deleted.
Compressed commands/readback: `results/p-build-retirement-20261014/`.

## Graph payload mistaken for a command log, 2026-10-14

The [WK preparation recovery and CSV](../../../archive/history/wk-runs/wk-20261014T114931Z-load-preparation-recovery.md) reproduce `KeyError: rc` on real unit 597: the cache saver inspected the retained native source graph as a command receipt. The join stopped reporting after 100 preparations while its executor continued queued work, retaining 149 scratch directories and 9.44 GB. Retain auxiliary JSON unchanged, inspect exits only in command logs, and require command evidence; 23 preparation controls pass. Stop the affected controller before disk exhaustion, publish the inventory/compressed preparation outcomes before scratch retirement, then resume its frozen compilation and saved objects. A reproduction supports this diagnosis without pretending the unavailable live traceback was captured. No KVM admission follows from successful host preparation.

The [October15 resource-scanner recurrence/CSV](../../../archive/history/wk-runs/wk-preparation-resource-metadata-20261015.md) reaches the completed preparation pass, then the separate retry reader makes the same metadata/command assumption. Actual unit10262 reproduces the missing `rc`; its command exit1 remains terminal after skipping auxiliary JSON. All69 existing batch controls pass. The original traceback is unavailable, so preserve the reproduction and phase/error separately. The same frozen driver resumes17,605 completed preparations and enters KVM with17,602 candidates (453 exact reused/17,149 fresh planned), without another whole-image batch or compiler rebuild. All command-log consumers need the data/receipt distinction, not just the cache saver.

The completed [scheduler/VFS module-cut report](../../../archive/history/wk-runs/wk-scheduler-cut-20261015T052501Z/analysis.md) exposed an extract-size recurrence: its combined `blocking-callees.csv` exceeded1 MB and stopped publication after both arms had finished KVM. The controller traceback is retained in `results/wk-scheduler-cut-20261015T052501Z/build-logs/controller.log.gz`. Replaying the saved results through the existing900 KB table splitter retains every blocker in `blocking-callees.csv` and numbered continuation parts; no compiler or KVM rerun is needed. Apply the size bound to dependency extracts as well as per-function tables.

RT's [entry-inlining run](../../../experiments/rt-live/inline-analysis.md) reports136 typed inputs already missing from a232-name admitted selection. The [WK retention repair](../../../archive/history/wk-runs/wk-sched-compiler-refresh-20261015T074803Z/source-retention.md) preserves final own-admitted typed source inputs in a compressed runtime bundle before deleting intermediate unit/object directories; missing historical units remain explicit. Symbol-to-run-ID manifests feed RT's existing preparation interface, and119 host checks retain byte/retirement/publication evidence. The two newest full-run bundles survive cleanup; compact older history does not accumulate them. This removes a future input-loss barrier, not an observed new admission or in-place execution.

The [October15 scheduler regression-input recovery/CSV](../../../archive/history/wk-runs/wk-sched-compiler-refresh-20261015T084851Z/completion.md) follows the same retired-input trap for failed bodies: the runtime archive correctly retains only133 own-admitted final units, so it omits the ten first-stop regression inputs. All20 actual previous/current pre-lowering compile inputs are recovered by their recorded experimental cache hashes and kept compressed before cache collection. They occupy687,302bytes and are explicitly not final runtime `types.bc`; the producer records the hash before lowering. This restores diagnostic inputs for owner replay without copying canonical IR or rerunning compilation/KVM; no admission or unique causal attribution changes.

The [085237 BusyBox failed-input readback/CSV](../../../archive/history/wk-runs/wk-busybox-open-scope-20261015T085237Z-result/completion.md) first assumes the preceding035022 typed-source ZIP exists, but that run predates preservation and the archive is absent. Keep the initial stopped reader, leave prior final typed hashes unestablished rather than reusing pre-lowering hashes, and retain all26 current failed-root typed inputs before cleanup. Their compressed8,447,531-byte archive is explicitly diagnostic/non-admitted; both it and all85 admitted inputs are independently SHA-read. No canonical artifact or replacement body is invented.

The [reviewed BusyBox retirement/CSV](../../../archive/history/wk-runs/wk-busybox-retirement-20261015.md) finds a waiting publisher still holding report hashes from before audited enrichment. Do not delete against a stale or merely local report: re-read every current final analysis/CSV against origin/main, then retire with those exact published hashes. Only the waiting observer is stopped; the compiler/KVM controllers and both typed-source archives remain. Five generated paths retire after d480192c4, and the already queued compiler follow-up starts from the actual retirement receipt.

The [October15 cache-bound recovery/CSV](../../../archive/history/wk-runs/wk-cache-bound-20261015.md) distinguishes historical accounting from current use: the resumed whole-image host bulk-pins every old snapshot blob, leaving196.34GB protected without live result/build links. The real sweep remains232.10GB against200GB. Restore historical counters/sets/elapsed time without re-pinning them; actual reads/writes retain the same locked claims and linked inputs stay protected. A negative control reproduces the uncollectable old lifetime;118 controls pass after the repair, with removed old outputs becoming real cache misses. Replace only the frozen host controller after pushing the repair, recover the same compiler/preparations/actual verdicts, and report the post-recovery bound rather than claiming a successful collection from a failed sweep.

At joined compilation/preparation boundaries the producer rotates its active journal, retaining counters but allowing completed unlinked intermediate outputs to age out. Live result/build links and new read claims retain their normal protection. The linked-next-phase-input control exercises collection and a fresh claim after rotation, so fixing resume accounting alone does not leave a fresh full run accumulating every completed phase.

The same [cache-bound recovery/CSV](../../../archive/history/wk-runs/wk-cache-bound-20261015.md) confirms the repair live:17,605 preparations and8,259 exact verdicts are restored with the frozen driver unchanged; collection falls232.99→190.00GB, and independent complete-cache du reads191.03GB under200GB. Keep the old61 numbered guest archives and cached archive before reusing batch ordinals. The packed cached archive uses concatenated gzip members: tarfile stream mode r|gz stops early, while gzip-backed r:gz reads it; normalize ./ID.json basenames and exclude diagnostic JSON members. Retain the stopped reader, correct the decoder, and do not infer corrupt evidence or completed loads from filenames.

The final bound report initially stops because one-page compaction joins its Cache bound prefix to the dependency paragraph. The same report retains that stopped host script/error; preserve the measurement label on its own line and across full-run page replacement. Six existing headline controls pass. The corrected gzip-backed archive audit retains8,261 prior JSON results, of which8,259 match the restored cache exactly; two ENOSPC observations remain fresh checks. Neither the initial stream-reader error nor archive filenames establish corrupt data or complete verifier results.

The [October15 publisher repair/CSV](../../../archive/history/wk-runs/wk-retirement-refresh-20261015.md) removes the stale-hash wait exposed by the085237 recovery. Refresh current report/CSV hashes while waiting, retain every originally required extract, and require all current files to match origin/main before deletion. A real temporary Git-tree control leaves generated files intact while the added completion table is unpublished; after it becomes visible, the old snapshot still blocks while the refreshed observer retires correctly. All26 publisher controls pass. Raw source/test/receipt evidence is compressed under results/wk-busybox-open-scope-20261015T124019Z/retirement-refresh-20261015/. Existing loaded observers are not restarted and no admission/real-entry count changes.

The15:02Z [whole-cache readback/CSV](../../../archive/history/wk-runs/wk-cache-bound-20261015.md) records312.55MB from root-only `du -s`, versus191.84GB with `du -sL`: externally linked generated blobs and records must be included in the actual bound. Keep the incomplete observation distinct from the corrected headline. The18:43Z recurrence also returns du status1 when an active writer's `.zip.<id>.tmp` disappears during traversal; retain stdout/stderr and retry without stopping the batches. That partial count is not a successful complete-cache reading; compressed evidence is in `results/wk-20261015T143402Z/cache-readback-1843Z/`. The same turn's [queued-image readback/CSV](../../../archive/history/wk-runs/wk-refresh-queue-20261015T1502Z.md) stops on an unavailable optional Python ELF package before any launch; the existing standard-library ELF64 reader format recovers an in-memory BTF comparison without copying the image/BTF, installing a dependency or inventing another guest run.

The [automatic regression-input retention/CSVs](../../../archive/history/wk-runs/wk-regression-input-retention-20261015.md) closes the manual race above: before BusyBox or scheduler scoped retirement, archive actual current typed inputs for admission losses and earlier first stops, and require their manifest/count extracts to be pushed too. The actual105555Z→124019Z replay keeps three preserved failures and reports four already missing inputs; after unit deletion, the same diagnostic archive replays without losing bytes or inventing current inputs from old hashes. Four retention,27 publisher and nine scheduler-follow-up controls pass. Reload only waiting report/successor observers to adopt the repair; leave compiler/guest controllers unchanged.

The [October15 retired-baseline recovery/CSV](../../../archive/history/wk-runs/wk-retired-baseline-recovery-20261015.md) finds a warm BusyBox controller still opening the original184705Z raw table and auxiliary sidecar after compaction. Read surviving originals through the direct/compact-history reader; preserve the preceding actual native exclusions and observed real BPF auxiliary edges before restarting. The global preparation bytes reproduce exactly, but the missing42 legacy admitted names are not the96 observed auxiliary targets: report the distinction, changed orchestration and zero recovered admission credit. Thirteen controls pass. This recurrence adds no canonical copy or duplicate batch.

The [October15 common substrate composition/CSVs](../../../experiments/p-asm-files/common-context-20261015.md) initially follows borrowed kernel-source symlinks via copytree, growing a38MB snapshot to1.85GB. The owned copy is stopped and rebuilt with symlinks preserved; canonical inputs stay borrowed. Raw snapshot-followed-symlinks.log.gz records the observed size; no compiler/guest gain follows from that repair.

The [16:45Z WK cleanup/CSV](../../../archive/history/wk-runs/wk-pushed-build-cleanup-20261015T1645Z.md) finds obsolete derived image views and queue parsers surviving child-run retirement. Removing68 inactive paths reclaims1.38GB while preserving the three active batches and shared readers. Resolve image aliases when checking process references: a borrowed provider path can reach a WK-owned view. Published completed artifacts and stale proposed-queue scratch need different evidence; a pushed compiler pin establishes rebuildability, not experiment completion. Retain small receipts compressed and avoid archiving the images themselves.

The [scheduler eligibility prototype](../../../archive/experiments/proto/archive/performance/sched-eligibility-body-cost/analysis.md) encounters the same active-consumer retirement problem on October 15: its borrowed U libbpf archive disappears before a paired-controller rebuild. The failed compiler command remains in `results/proto-sched-eligibility-body-cost-20261015-01/attempts/07-variants/paired-build.log.gz`. Existing timing controllers were already statically linked; rebuilding the new controller against RT's retained archive restores normal loading. The study retains all independent checks and source-write declarations, and separately checks the transformed current RT object in its native-entry context. Publication of an archive owner's result does not by itself mean downstream compilation has finished using that archive.

The [scheduler state-update prototype](../../../experiments/proto/archive/performance/sched-state-update-cost/analysis.md) hits the same retired-tool problem at its native diagnostic link: P's pahole build path is gone while RT still needs its version 1.31 output conventions. Restore only the retained tool from `results/rt-rseq-switch-image-20261014-02/pahole.gz`, rather than rebuilding or copying canonical image/BTF/IR. The failed link remains compressed under `results/proto-sched-state-update-cost-20261015-01/image-build-02/`; the following link retains every original executable section and BTF byte. Own scratch is archived with full hash readback after the analysis/CSVs are pushed, leaving zero PX2 `.build` trees.

The [18:03Z WK diagnostic retirement/CSVs](../../../archive/history/wk-runs/wk-pushed-diagnostic-retirement-20261015T1803Z.md) refuses its initial plan because the persistent collector still holds stdout/stderr descriptors in an old, published diagnostic directory. No file is deleted by that stopped plan. Keep the active log directory and retire only the other five trees after archive/member checks. A completed experiment and old directory name do not establish that a process has released its output files; include ordinary output descriptors in the active-reference check.

The [scheduler CPU-query prototype](../../../archive/experiments/proto/archive/performance/sched-cpu-query-cost/analysis.md) hits the active-consumer retirement trap again: RT's borrowed derived component/libbpf/native-image paths disappear during setup. Read back only the required derived members from its verified compressed archive; expose the original native image through an anonymous memory descriptor instead of a disk copy. Do not resolve that descriptor path to the kernel's synthetic deleted memfd name: the linker must open the live /proc/<owner>/fd/<n> spelling while its owner remains alive. Freeze the previously executed linker after the live helper changes, preserve both failed link attempts, and retain every original executable prefix/BTF byte in the final diagnostic. Final normal KVM admissions and source comparisons pass; no canonical input is copied or borrowed tree deleted. Own scratch is compressed/member-checked and retired only after pushed analysis/CSVs.


P’s [October15 retirement receipt](../../../experiments/p-asm-files/pointer-record-abi-20261015-retirement.csv)
removes4,041,428,992 allocated bytes from766 paths after resolving raw citations
and linked CSVs at pushed commit0a925fa2c. Open files and WK image symlinks retain
their inputs. P’s active ABI diagnostic child was retained then, and retired
after its later analysis/CSVs were pushed in a09354ecc. Compressing the already
compressed historical results again would not provide this space recovery.

The [timed-entry repair/CSVs](../../../experiments/p-asm-files/timed-entry-context-20261015.md)
finds two generated metadata objects removed by P cleanup while RT's consumed
thin archive still references them. Restoring their257,604 retained bytes
repairs that input gap. The old initcall-order archive also names retired IR;
reuse the retained source order and check every current selector instead of
restoring a large IR tree. Open descriptors and symlinks alone missed these
archive-member dependencies. The two metadata objects remain active inputs;
the failed relinks are retained with the corrected build evidence.

The [20:30Z urgent WK retirement/CSV](../../../archive/history/wk-runs/wk-urgent-disk-retirement-20261015T2030Z.md) deletes 368 already-published paths/3.65GB directly, preserving only consumed comparison/source metadata from older scopes. Post-removal readback also finds that the scheduler’s historical bootstrap serial-log symlink points to an independently retired P result. The three metadata inputs actually read by the active controller remain available and all six batch/controller/collector processes are alive. The published registration analysis remains evidence for that completed boot; its retired raw serial payload is reported unavailable, not silently regenerated or claimed retained.

The [October15 repeated-retirement readback/CSV](../../../archive/history/wk-runs/wk-retirement-receipts-20261015T2204Z.md) finds that a scheduler observer deletes four generated directories, then the successor’s repeat retirement overwrites the receipt with an empty list. Preserve the union of recorded removed paths when retiring again against current pushed evidence. The past overwritten list is not reconstructed; BusyBox’s intact five-path receipt and the scheduler stdout remain separate evidence. All29 publisher controls pass, including a second call after paths are absent. No byte reclamation or compiler/KVM result is inferred.

The [October15 live-cache readbacks/CSV](../../../archive/history/wk-runs/wk-cache-bound-20261015.md) at22:51 and23:25 return du status1 when an atomically renamed ZIP temporary disappears during traversal. Their partial totals are not complete-cache bounds. Keep stderr and retry while writers/collector continue; the clean23:27 retry measures192,455,954,432 bytes. Do not confuse whole-cache du, tracked collector bytes and workspace free space, or stop real compilation to make a cosmetic size observation succeed. Exact initial/retry commands and outputs remain in the analysis’s cited compressed raw.

The [U inert-declaration comparison](../../../archive/experiments/u-imports/inert-declarations-20261015/analysis.md) found another consumed sidecar: compiler CPU-read lowering reads the image-adjacent `kernel/bpf/helpers.o` IR. Retiring its symlink changed the producer even though kernel ELF/boot hashes were unchanged. Restore the same borrowed target and rerun both compiler arms; exact assembly-input equality with the previous run and unchanged loaded objects separate the declaration-rule advance from that setup difference. Keep this active IR symlink alongside machine-object links during later retirement. The borrowed object itself was never removed, and no prior full-file hash is invented.

The [October16 per-CPU image handoff/CSV](../../../archive/history/wk-runs/wk-sched-compiler-refresh-20261016T000746Z/cpu-instance-handoff.md) boots and registers7,321 IDs successfully, then its copied host reader fails because P already retired the derived image's .config symlink. Preserve that post-boot failure separately; do not rerun a successful guest to manufacture the absent file or label the shared-base checksum as an observed new-image config hash. The actual guest/BTF/registration and executable2,048-cap observations remain valid, while configuration inheritance is reported with its exact evidence limit.

The [same-run image-view repair/CSV](../../../archive/history/wk-runs/wk-sched-compiler-refresh-20261016T013806Z/image-view-repair.md) also finds a retired image-adjacent loader library before compilation. Keep an owned input view borrowing the unchanged boot/ELF, matching loader library and native-inline object. Report the base configuration as inherited, preserve the failed setup, and resume the frozen run; unchanged boot hashes alone do not establish complete host inputs.

EV’s [224-entry cleanup](../../../experiments/eval/union-cleanup.csv) initially
reuses `followup-cleanup.csv`, overwriting the earlier 185-entry deletion
extract in422f305d9. The build deletion itself followed pushed analysis43dc44657.
Commit9e56abcde restores the older CSV byte-for-byte from43dc44657 and names
the new extract `union-cleanup.csv`; both historical deletion records remain.
The [evaluation README](../../../experiments/eval/README.md) records the correction,
and raw `results/ev-eval-20261016-06/cleanup-{collision,correction}.diff.gz`
retains both actual diffs. A generic follow-up filename can collide across
cohorts even when every staged path is owned; scope new extracts to the cohort
and preserve earlier records. The correction performs no additional deletion.


The October16 [bitfield ABI replay](../../../archive/experiments/p-asm-files/native-bitfield-results-20261016/analysis.md) repeats the generated-output EXDEV above: moving the freshly generated native bitcode across the /tmp/workspace mounts succeeds after rename refuses. Canonical IR/BTF/images remain borrowed in place; the diagnostic CSV retains the failed rename.


The October16 [erased callback step](../../../archive/experiments/p-asm-files/native-erased-callbacks-20261016/analysis.md) observes the P pahole1.31 build tree disappear after image linking but before its next family invocation. A tool can be an active run input between opens; absence of an open descriptor at one instant does not establish retirement safety. The completed image/registration evidence remains valid; final small-family controls explicitly use installed1.25. No claim is made about who removed that tree.

The [RT export-resolution retirement](../../../experiments/rt-live/export-symbol-analysis.md) removes pushed scratch and superseded log bulk, then stops on a differing duplicate ELF before writing its final inventory. The old image is retained; exact earlier deletion totals are unavailable and stay blank. The difference comes from a diagnostic section dump rewriting only the ELF container, with loadable sections/BTF/symbols and boot images equal. Record the intended inventory before deleting, then update completion separately, so a later refusal does not lose earlier removal evidence. The final readback scratch uses that ordering and leaves two RT roots. [Retirement and unknown totals](../../../archive/experiments/rt-live/export-symbol-data/retirement.csv).


The [October16 BusyBox native-frame repair/CSV](../../../archive/history/wk-runs/wk-busybox-open-scope-20261016T113039Z-native-frame-repair.md) repeats retirement between compiler reads: a borrowed `native_inline.o` symlink became dangling while a root's cache input was being rechecked. The resulting FileNotFoundError is an interrupted host operation, not an admitted or refused body. Restore only the exact232,832-byte derived helper from the run's saved compressed input and verify its recorded SHA-256; canonical assets stay borrowed. Future run input selection captures this helper before returning it, so later retirement or replacement cannot change the input. The removal/replacement host control and46 existing image/cache controls pass; frozen active compiler settings and verifier limits remain unchanged.


The [October16 interrupted-full scratch retirement/CSV](../../../archive/history/wk-runs/wk-full-input-loss-scratch-20261016.md) finds17.60GB of generated driver/join scratch under a load-preparation tree that the existing resume path unconditionally deletes. After its57101-file inventory/analysis were pushed and the retained compile archive passed full CRC readback,the scratch was removed with no open reader. Keep22812 compiler rows,18166 terminal objects,6031 compressed loads and CAS records for exact-input recovery. A missing canonical image blocks replay;retiring disposable derivatives can recover disk without deleting that recovery evidence or borrowing a different image. Allocated-file totals and concurrent filesystem free-space movement remain distinct.

The October17 [EV-to-WK retirement/CSV](../../../archive/history/wk-runs/wk-ev-raw-retirement-20261017/analysis.md) removes41 pushed EV raw directories (154,329 regular files;5,956,108,288 allocated file bytes) after their source analyses and small CSVs are verified on origin/main. EV39 remains because the actual EV42 cryptographic-client continuation consumes its executed-tools foundation;the newer date alone would not identify that dependency. The active EV42 build/raw and all borrowed images survive. Deep raw replay of retired results is unavailable;committed counts,refusals,timings and limitations remain.


The [October17 NULL-composition lifecycle/CSVs](../../../archive/experiments/p-asm-files/native-null-composition-20261017/analysis.md) repeats EXDEV when moving generated outputs from /tmp into the workspace. Its dependent shell incorrectly continued to publication;finish and byte-check cross-filesystem moves before the dependent publish. During handoff,coordinator0132 pruning also removes the borrowed SC native_inline.o and old source tree after the final KVM run. Recover only the exact232,832-byte helper from WK saved native-inline.bc.gz and match SC’s committed2ecc8ab4 hash;all durable thin members then resolve,with no executed image/aggregate change. Future builds coalesce current L1. After pushed evidence,retire488,022,016 allocated bytes with0 open readers,retaining two lane roots and six encoder-input symlinks;raw remains compressed.

The [October17 retained-memory build archive](../../../archive/experiments/u-imports/required-memory-inlining-20261017/analysis.md) catches two changing-input failures: an active guest serial.log, then a build directory whose entries change during tar. Neither archive authorizes retirement. Finish build and guest producers before the final snapshot, keep raw guest triplets separately, and verify every archived file against the stable source before removing the pushed tree. The failed archive attempts remain identified in archive-retry.txt.


The [October17 native-subset scratch readback](../../../archive/experiments/wk-whole-kernel/open-image/wk-open-image-20261017T054227Z/native-subset-disk.md) finds1.3GiB of per-root declaration files in the active BusyBox controller. These are regenerated metadata inputs, not canonical IR. The new whole-image mode retires each private declaration after the terminal compile cache save; the already-frozen controller retains its code identity and has equivalent host cleanup only after a batch's audited CSV/RT handoff is pushed. Delete no declaration still consumed by a compiler thread or later stages.


The [October17 pushed-output retirement](../../../archive/history/wk-runs/wk-disk-retirement-20261017T0635Z/analysis.md) removes completed WK build scratch and old scoped raw only after pushed analysis/CSV readback, keeping two active build trees. It stops the idle scoped successor watcher before publication can launch a third tree. The active BusyBox predecessor remains an input despite being pushed; completed scheduler runtime inputs and actual tools stay compressed. File-entry/block sums and whole-workspace free-space observations are reported separately.


The [October17 native-entry context rebuild/removals](../../../archive/experiments/p-asm-files/native-entry-context-20261017/analysis.md) repeats the live-thin-member trap:prior cleanup removed native_set.o and native_inline.o still named by the retained archive. Regenerate both from retained source before linking;the current checkpoint keeps every consumed member. Retire the two older already-pushed image views (168697856 allocated bytes). Current execution raw retires only after this analysis and bounded CSV extract push.

RT’s October 17 [batch13 instruction export](../../../experiments/rt-live/image-intake-analysis.md#batch-13-2210-linked-together-cancellation-recovery-remains-separate) stops at the 1 MB CSV check: 18 new roots produce an intentional 1,152,760-byte machine-instruction table. Reuse the switch collector’s existing record partitioner rather than dropping instructions or inventing another writer. The two parts reconstruct all 11,959 rows byte-for-byte, and 41 aligned native caller edges remain. The failed export and full original table stay compressed in the postprocessing replay. This changes host evidence packaging, not any program, runtime call path or verifier result; bulk verifier/register traces remain raw diagnostics.

The [agent order follow-up](../../../experiments/eval/agent-evolution/task-agent-reuse-order/analysis.md) exposes a postprocessing dependency after legitimate retirement:the qualification-cost reader consumes only committed holdout CSVs,but unconditionally writes its source gzip into the now-deleted holdout raw directory and raises FileNotFoundError. Its CSV outputs already match the pushed bytes. Make that optional archive conditional on the raw directory existing;do not recreate an old results path or fabricate raw evidence. The corrected host rerun exits0 with byte-identical CSVs and no new KVM or directory. Actual before/after diagnostics are `results/wk-task-agent-reuse-order-20261017T105750Z/posthoc-{before,after}-retirement-fix.json.gz`;the adjacent lifecycle CSV retains both outcomes. Required replay inputs and optional archival side effects have different lifetimes.


The [October17 external-constant step retirement/CSVs](../../../archive/experiments/p-asm-files/external-constant-scopes-20261017/analysis.md) hit a borrowed tool-directory alias:Path.is_dir follows a symlink,but shutil.rmtree refuses it. The first attempt had already removed own scratch before stopping,so its freed-byte total remains unmeasured. The corrected attempt saves an lstat-based manifest before deleting,unlinks aliases without following their targets,and records50798592 remaining allocated bytes as a lower bound. All41 active thin members and one actual P build root remain;the execution analysis/CSVs were pushed before raw deletion.

The [WK bulk-scheduler reader control](../../../experiments/wk-whole-kernel/scheduler-bulk-bindings/analysis.md) repeats the complete-dependency extract limit on saved earlier strict-cut metadata:827 rows produce9,560,114 bytes when every blocking-callee set is retained. The1MB assertion stops the first host export;the existing900KB partitioner then preserves every name and dependency in numbered CSVs. Do not clip callee lists or infer new admission from this packaging repair. Raw:`results/wk-scheduler-bulk-bindings-20261017T184208Z/reader-prior-metadata-control.json.gz` and `reader-prior-metadata-success.json.gz`;the adjacent control CSV records zero new KVM calls and the still-pending new cut.

The [WK collector continuation](../../../experiments/wk-whole-kernel/scheduler-bulk-bindings/analysis.md) finds its `--legacy-run` guard still naming the stopped October12 run. That selector conservatively reads/protects newer legacy receipts even after the named writer is gone. Observe0 old-run processes and held current pin journals for both live WK compilers;acquire the replacement collector's shared guard lease before terminating the old collector. Remove only that obsolete legacy selector,retaining the200GB limit,current pins/symlinks and missing-output cache misses. Its completed pass leaves189995163648 allocated bytes bounded,with788 unused blobs removed. The first post-restart reader refuses the old collector's still-present packet;the later completed accounting is distinct. A separate60s du attempt times out and receives no size claim. These are allocation/operational observations,not proof of a timing improvement or net filesystem space freed. Raw:`results/wk-scheduler-bulk-bindings-20261017T184208Z/cache-collector-restart.json.gz` and `cache-completed-collection.json.gz`;the adjacent collector/collection/failed-readback CSVs retain the evidence.

The [fourth cached-entry intake/CSV](../../../archive/experiments/wk-whole-kernel/ready-entry-round4/analysis.md) reuses the pushed third replay after the second full raw retired. Its first setup still resolves the deleted second parent because Python bound the old BASE in a default argument; it refuses before creating raw/build or invoking compiler/KVM. Resolve the configured parent at call time. Two host controls retain explicit-parent and new-scope behavior; this repairs replay orchestration,not admission.

The [application study retirement](../../../archive/experiments/eval/application-evolution/post-retirement-readback.csv) reproduces16 tables and6 controls from compressed frozen inputs after deleting its pushed build. A subsequent default invocation exposes a separate dependency on the deleted scratch executable(FileNotFoundError). Product controls now build their adjacent committed compiler source in temporary storage by default,and retain the explicit archived-tool override for historical replay. The actual failed/default-fixed outputs and6 passing controls/41,010 native effect pairs remain in the same compressed run;no permanent scratch build is retained and no KVM result changes.

The [local-atomic evidence replay](../../../archive/experiments/wk-whole-kernel/local-atomic-authority/analysis.md) first tries hardlinks from workspace output into the system temporary filesystem and receives EXDEV(18). Its [host-only diagnostic](../../../archive/experiments/wk-whole-kernel/local-atomic-authority/readback-transport.csv) is saved compressed under `results/wk-local-atomic-authority-20261018T050307Z/`. Put the temporary receipt readback on the same filesystem before hardlinking;the corrected replay reproduces23 tables and84 host controls,then removes its temporary directory. No canonical input is copied and no compiler/verifier verdict changes.

The [October18 untried entry wave](../../../experiments/wk-whole-kernel/open-entry-wave/analysis.md) hits the borrowed-SDK recurrence:the prepared22-entry cohort is ready,but another lane has retired `.build/rt-scheduler-frontier-20261015-07`. The first manager build refuses missing `bpf/bpf_helpers.h` before any KVM call(`results/wk-open-entry-wave-20261018T053922Z/entry/runtime-missing-sdk.gz`). Rebuild the minimal field-authority objects and ordinary workload from the recorded committed source in owned scratch,and consume the repository headers/library explicitly. A source-admitted cohort is not an SDK ownership lease;keep exact consumed support compressed before retirement. The guest image,bytecode and verifier limits are unchanged.


The [October18 P bulk-adapter retirement/CSVs](../../../archive/experiments/p-asm-files/variadic-bulk-20261018/analysis.md) finds that one top-level build directory still accumulated10.4GB of old images,archives and source relocations. After pushing the execution analysis and extracts,delete13,789 obsolete paths and retain only163 checked current artifacts,including the actual image and51 entry objects;the build falls to104,370,176 allocated bytes. Removed allocation is summed by path,not claimed net shared-disk reclamation. Keep phase intermediates only until their consumer finishes;old image subtrees and archives also count toward the requested3GB lane limit. Canonical inputs,foreign builds and current compressed receipts remain.

The same [open entry wave readback](../../../experiments/wk-whole-kernel/open-entry-wave/independent-readback.csv) needs the live cohort CSVs as well as Python source:the first archive omits `live/functions.csv` andthe frozen report refuses FileNotFoundError(`readback-missing-live-tables.gz`). Retain the small consumed CSV closure. The older NULL replay also needs its actual `readers/hint_triage.py`,not a same-named older frozen implementation without `null_argument`;the failed receipt is preserved before selecting the matching reader. The corrected replay reproduces26 current/7 older tables,withonly the relocated host log-path prefix rebased. These are host evidence dependencies,not altered execution/verifier results.


The [helper exit-cost follow-up](../../../archive/experiments/eval/helper-exit-costs/analysis.md) repeats the replay-input ordering trap: its first archive predates retained-artifacts.csv,so the standalone materializer stops with a missing ZIP member. The failed readback is retained in `results/wk-helper-exit-costs-20261018T071434Z/initial-materialize-stop.json.gz`. Generate the actual derived-triple table before freezing readers/inputs;the repaired shared run archive now includes it,and frozen materialization must succeed before scratch retirement. This changes no guest result or canonical input.

The [later WK atomic archive replay](../../../archive/experiments/wk-whole-kernel/local-atomic-followup/analysis.md) records every regular receipt but initially omits the directory alias `entry/kvm→runtime`;the frozen collector refuses at compiled/linked.csv.gz before reading a guest verdict. Preserve that host refusal(`results/wk-local-atomic-authority-20261018T080331Z/initial-independent-entry-alias-refusal.json.gz`) and reconstruct the original relative alias in temporary readback storage. Byte inventory alone cannot establish a consumed directory layout. Require the corrected table replay before deleting expanded source/load inputs;no saved guest bytes,compiler output or verifier result changes.


The [October18 P860-caller shared-pipeline run/CSVs](../../../archive/experiments/p-asm-files/binding-latest-20261018/analysis.md) shows completed driver/field intermediates accumulating across the two catalog arms. Retire the obsolete whole-body object,load bitcode and duplicate original/final field tables after retaining load.o,merged.fields and terminal IR. Two actual phase passes remove14942 paths;1658 retained object/authority pairs match their recorded hashes after the second pass. All1690 actual verdicts replay,and two existing source-orchestration controls pass. Per-path allocated totals are not net shared-disk reclamation. The one owned P build stays1.7GB;unpushed raw remains until the analysis/CSVs are pushed.


The [task-scoped crypto measurement](../../../experiments/eval/framework-task-crypto/analysis.md) needs bounded numbered extracts for a fixed5,000-job future horizon. Shared measurement tables now retain every row in ordered parts of at most1MB,while small extracts keep byte-identical names/content;all24 preceding task tables replay unchanged. The host control also reproduces Python CSV's default131,072-character field refusal on a valid200,007-byte CSV (`results/wk-framework-task-crypto-20261018T113312Z/host-large-field-refusal.json.gz`). The shared plain-table reader accepts fields within the existing1MB file bound. Four focused controls cover quoting,UTF-8 bytes,part shrinkage andindivisible oversized-row refusal;the full21-method measurement suite passes. These are host packaging/parser changes,no guest or verifier semantics change.


[October18 P/SC retirement](../../../archive/experiments/sc-static-calls/PUSHED-RAW-RETIREMENT-20261018.md) finds8 old SC raw directories still using921,710,107 logical path bytes after all SC build trees were removed;the largest is a705MB diagnostics archive. Every citing analysis and adjacent small CSV already matches pushed origin/main,and no live file descriptor reads these directories. Retire those raw paths largest first instead of preserving rebuildable diagnostic archives indefinitely;canonical symlink targets stay untouched. This is disk maintenance,no new execution or admission.

The [October18 inactive WK/EV raw retirement](../../../archive/history/wk-runs/wk-results-retirement-20261018T1305Z/analysis.md) catches a metadata-archive alias recurrence before deletion: Python tarfile records a borrowed canonical definition symlink, then its member readback cannot resolve the resulting absolute target. The [host failure extract](../../../archive/history/wk-runs/wk-results-retirement-20261018T1305Z/initial-failure.csv) preserves the actual exception. Exclude borrowed symlinks from a historical metadata capsule instead of following them into canonical data. The corrected capsule is byte-read back before removal; published analyses and CSVs establish the old results, while active commands, open descriptors and build aliases determine input lifetime. Archive readback is a host diagnostic and adds no execution or admission evidence.


The [October18 RT raw retirement](../../../archive/experiments/rt-live/raw-retirement-20261018/analysis.md)
finds most remaining lane storage in compressed replay archives after build
retirement. Under the operator's keep-only-active-inputs instruction,remove
108 pushed raw roots largest-first (69,372 files/13,763,723,264 summed allocated
path bytes),after unchanged pushed analysis/CSV and active-reader checks.
Preserve shared execution images and the failed-version ledger. The common
3,381-name coverage set remains identical after deletion;committed extracts
remain the historical evidence,but those raw archives are no longer available.
Capturing the next scoped inputs before removing their producer archive keeps
the active run intact. Archive retention alone is not disk retirement.

The [October18 mutable-table replay](../../../archive/experiments/u-imports/array-access-20261018/analysis.md) initially snapshots the whole tracked RT directory, including1.5GB of old image-intake result tables. Remove unused result data from a compiler-source snapshot and borrow canonical full IR only at its original path; the explicit selected units and consumed binaries are sufficient. The measured pruning removes4,318 unused copied tables/full-IR hardlink paths,2.43GB logical path bytes including shared hardlinks, without touching their originals. This is preparation cleanup, not a measured filesystem-space gain or deletion of unpushed execution evidence. The [October27 host-retry snapshot/CSV](../../../archive/experiments/compiler/p-verifier-scope-20261026/current-source/host-retry-resume/snapshot-correction.csv) first selects 812,241 paths by sweeping per-provider symbol-query logs. That incomplete observer is stopped and retained; a corrected first B snapshot checks 52,041 actual inputs/results, and the final three-option checks preserve 149,430 files without deleting measurements. Snapshot only the consumed inputs and outcomes needed for the handoff; preserving all source data does not require hashing every diagnostic view again.

The [October18 completed compiler-log bundle](../../../archive/history/wk-runs/wk-compiler-log-bundle-20261018T1837Z/analysis.md) repeats small-file block overhead: 352,092 gzip logs occupy 1,442,168,832 allocated file-path bytes before bundling, versus 158,056,448 afterward. Every member hash and all 11,044 noncompiled raw-row diagnostics survive the shared RawDirectory reader unchanged. The diagnostic population includes 1,266 auxiliary/metadata rows; it must not be counted as additional originals. Final units and objects remain active comparison inputs.

The batch path already bundled its logs; the whole-image supervisor omitted the terminal root tree. It now uses the same retention helper after controller exit and a terminal pending=0 result. Twelve host controls retain pending logs; adopting unchanged compiler PID 1151738 restarts no compiler or KVM work. This is storage handling, not an admission or performance measurement.

The [October18 cohort host controls](../../../archive/history/wk-runs/wk-current-closures-20261018T2032Z/analysis.md) initially fail after U retires its raw:the test starts an empty scratch normalized directory and then requests functions.csv. Seed that scratch from the committed,checked source-cohort extracts;the production fallback still compares all bindings,entry words andworkload receipts. All25 methods pass,including explicit zero-hit andwrong-jump mutations. These are host fixture controls,not reconstructed KVM evidence or a reason to retain retired raw.

The [October18 agent-loop packed replay](../../../experiments/eval/agent-evolution-memory-20261018/analysis.md) finds 168763 per-file gzip views occupying692113408 allocated path bytes although each original5,260-job guest output.tar.gz isabout580KiB. All10 packed guest outputs match their normalized members byte forbyte;reconstructing only from those archives reproduces56 primary CSVs,with no compiler orKVM calls. The [retirement plan](../../../experiments/eval/agent-evolution-memory-20261018/normalized-retirement-plan.csv) removes duplicate views onlyafter analysis/CSV push,retaining original packed outputs,serial logs andconsumed inputs. Per-file compression doesnot avoid filesystem block allocation;packed source receipts permit replay after view retirement.

The [October19 retained-version completion](../../../archive/experiments/eval/global-resident-versions/analysis.md) catches an earlier retirement boundary:the current-run pointer can name a successor before its first batch exists,while RT intentionally keeps the previous published source. Retirement now uses the same published-source selector instead of current-run inequality. A host regression witha pending successor refuses deletion before any intermediate read/removal;13 watcher controls pass. This prevents a potential premature retirement;no consumer input was deleted in the diagnostic. [Control extract](../../../archive/experiments/eval/global-resident-versions/retirement-source-controls.csv);raw host log under `results/wk-global-resident-20261019T030441Z/`.

The [October 19 full-corpus retirement](../../../experiments/wk-whole-kernel/open-image/wk-open-image-20261018T032107Z/raw-retirement-readback.csv) first refused deletion because a WK `--follow-current` frontier reporter still named the old epoch in its startup argv. Inspection showed that it followed the new published prefix. Restarting only that metadata reporter under the publication lock with the actual current epoch preserved its work and made the old input inactive; no compiler or guest was restarted. After all20,965 old compiled/own/load rows matched pushed CSVs,48,344 old raw files were retired (666,112,000 allocated regular-file path bytes). The two newer full corpora and active scoped SDK remain. Compact evidence: `results/wk-open-image-20261019T033119Z/retired-wk-open-image-20261018T032107Z/`;the first refusal is not a failed compiler/verifier result or a reason to bypass active-input protection.

The [October19 file-loop extract](../../../experiments/eval/agent-atime-20261019/analysis.md) grows a queued240-row unsuffixed application CSV into21,040 rows across sub-1MB numbered parts. The writer correctly removes the obsolete file, but its unpublished queue entry also needs replacement. Reconstructing the original240 rows byte-for-byte matches the queued hash before removing only that untracked pending path;all new parts remain queued. Raw `results/wk-agent-atime-20261019T041236Z/table-supersession.json.gz` records both populations. This is a packaging change,not deleted measurement data or new execution.

The [October19 growing census prefix repair/CSVs](../../../archive/history/wk-runs/wk-csv-supersession-20261019/analysis.md) repeats queued CSV supersession: the exact 3,904-row pending table is 996,837 bytes, then grows into two numbered parts. Its old tracked pathname remains queued after the writer removes it. The old queued SHA reconstructs byte-for-byte from the replacement prefix. The publication API now accepts the writer's explicit retired paths, committing tracked deletions and removing untracked queue entries; an unannounced missing file or a recreated retired path still stops publication. Eighteen local-Git controls pass, including exact-commit push retry and foreign staged-file preservation. Compressed old/replacement rows and test output remain in the cited active census raw. No verdict, compiler/KVM call or verifier meaning changes.

The [October19 credential-service measurement](../../../experiments/eval/accounting-service-agent-20261019/analysis.md) emits millions ofper-request CSV rows. The actual full-table guest reaches results export,but serial transfer exceedsits1200s deadline;workload completion isnot established.retain the partial archive/serial andgive no functional/timing credit. Charge itsactual1204.773s hostwall. Optional per-batch response-validation counts andmin/median/p95/p99/max logging reduce transport volume without dropping response checks;this logging change starts a separate measurement cohort andisnot a causal transport-only speedup. Reusing the retained guestfs then causesFileExistsError beforeQEMU;use a fresh cohort staging namespace,retain that zero-KVM refusal andcharge itswall too. [Attempt andcost CSVs](../../../experiments/eval/accounting-service-agent-20261019/attempts.csv) provideevidence;no raw data orcanonical asset isdeleted orrelabeled. The [October29 argument-list class](../../../archive/experiments/p-compiler/c5-vaend/analysis.md) repeats that guest-staging collision while reusing one compiler build. Use `retire_staging=True` for completed guest staging and a separate raw directory for each retry: the exporter overwrites ordinary files at a reused output path. All original archives and consoles survived in the shared transport’s per-run directories and were recovered; overwritten ordinary copies do not establish loss of those original bundles.

The same [service report](../../../experiments/eval/accounting-service-agent-20261019/analysis.md) can split a small CSV into numbered parts before a later observed-overlap refusal. That failed reader never submits its old filename deletion,so the queued unpublished basename outlives the file andcorrectlyblocks publication. The next successful writer explicitly retires its own missing queued CSV names aswell as its current split changes;the publisher still distinguishes tracked deletions from unpublished names. Keep the failure logs;never silently discard a foreign path orstage a nonexistent untracked filename.


October19 [P entry-class retirement](../../../archive/experiments/p-asm-files/native-entry-tail-20261019/analysis.md) first stopped before deletion because its archive validator assumed regular entries;the final archive contains17 symbolic links. Verify each link spelling as a link,without following it into borrowed canonical inputs,and verify ordinary member bytes separately. All1892 retired members and144 retained source/payload hashes were checked;the12-entry/60-byte-check readback remains unchanged ([archive extract](../../../archive/experiments/p-asm-files/native-entry-tail-20261019/retained-archive.csv)).

The [October19 SQLite cleanup audit](../../../archive/experiments/eval/sqlite-cli-agent-20261019/recursive-readback.csv) finds that its legacy helper checked20 top-level extracts while48 original analyses/CSVs were already committed. The18 primary packed tables replayed before deletion;the independent after-deletion audit confirms all48 published bytes,no missing data. The cleanup record now distinguishes those timings. `retire_eval_raw.pushed_extracts` performs the shared recursive check before future deletion;one actual local-Git control passes committed nested data andrefuses an unpublished nested change. Raw replay isunavailable after retirement;the historical replay result remains distinct fromthat post-deletion Git audit.

Shared-volume exhaustion recurs during RT controller and guest staging. Move only finished generated RT controller executables to `/var/tmp`, check their bytes and modes, and replace old build paths with atomic symlinks; retain raw evidence and canonical IR/BTF/images. Keep subsequent compiler/controller/guest builds on `/var/tmp`. The [inode-link batch CSV](../../../archive/experiments/rt-live/inode-links-source-batches-20261022/results.csv) preserves all twelve relocation rounds, their experiment names, counts, bytes, recorded free-space values and compressed records. In particular, the surviving-group pair completed both guest boots before host export exhausted disk; that evidence stayed intact and a fresh run followed relocation. The latest round moves eight finished controllers (57,605,696 bytes) after finding62MB free; no canonical input or raw output moves. The [time-conversion batch](../../../archive/experiments/rt-live/time-conversion-source-batches-20261022/analysis.md) adds a thirteenth round: seven remaining eligible finished controllers (50,404,984 bytes) move with the same checks and atomic aliases after finding41MB free; its CSV and raw receipt retain the actual count.

## 2026-10-24: node scratch evicted the workspace

`/var/tmp` and `/tmp` are in the container's writable layer on node will's shared root disk, not on the workspace volume. Lane scratch there grew to about 430 GB. At 07:11 UTC the node hit DiskPressure, the kubelet evicted the workspace pod and the kvm device plugin pod, and the workspace stayed down until 07:42. Recovery needed the scratch layer deleted with the old pod, and the evicted device plugin pod recreated so the node again advertised a kvm device. After the restart, Codex 0.164.0 could not resume older sessions (`list_turns is not supported`), so four lanes restarted in fresh sessions. Current scratch placement and limits follow the latest operator entry in [user instructions](../user-instruction.md). The hourly disk guard removes idle scratch whenever the node has less than 200 GB free.

The October 24 operator-reported node eviction exposed a separate capacity domain: WK unit links pointed into the lost /var/tmp/ebpfos-wk-cache, while the protected compressed snapshot survived on the workspace. A rebuilt image and its compiler temporary directory now live on the workspace; the initial child failed because its builder retired an inherited TMPDIR, then the child received its own persistent directory. WK now uses terminal-output caching with a 12 GiB serialized write budget, below the then-current 50 GB cache ceiling; lost cache backing is recreated locally, and old unit snapshots are not duplicated during new runs. One KVM smoke boot and 56 host controls are recorded separately. [Restart analysis/CSV](../../../archive/experiments/wk-whole-kernel/link-census/restart-image-20261024/analysis.md) cites the raw eviction, failed launch, allocation controls and successful boot.

The [U guarded-effects replay](../../../archive/experiments/u-imports/guarded-effects-20261024/analysis.md) reruns all 259 committed host controls after the October24 workspace expansion. A fresh source-query build and all seven outcome CSVs match the prior bytes; build/cache work stays in capped `/var/tmp` scratch and is deleted after pushed readback. Preserve concurrent test edits by replaying the committed tests; storage recovery adds no verifier or link gain.

The [shared effects-cache repair](../../../archive/experiments/u-imports/effects-cache-20261024/analysis.md) corrects its old 50 GB retained-CSV limit to 40 GB, with a 12 GB default on node scratch. Oldest images are removed first; an open snapshot keeps both durable output and summaries valid after another producer evicts or replaces the cache name. Concurrent publication and interrupted-copy controls pass alongside unchanged writer audits. These retained-CSV limits leave active compiler work to the lane scratch budget; no source fact or admission changes.

## Current phase journals and frozen compiler binaries, 2026-10-26

The [completed compiler/cache step](../../../archive/experiments/wk/wk-compiler-checkpoint-20261026/analysis.md) distinguishes frozen compiler binaries from a legacy Python controller. The current worker holds an active phase journal and releases temporary pins after joined compilation. Passing its cumulative manifest through `--legacy-run` would preserve prior-phase blobs again; that protection belongs to controllers without the journal interface. The recorded detached attempt is stopped before completion and restarted using current journals and materialized links. It removes 12,336 unused blobs and 3,261,747,200 allocated bytes, meets the 20 GB target and retains all 17,026 IR/object paths. The 40 GB lane cap, 24 GB cache write limit and verifier budgets are unchanged. The earlier wait session is unavailable without a start/exit receipt; the replacement records a detached wrapper PID and exit outcome. Raw commands, stop receipt and successful collection are under `results/wk-link-census-20261026T031352Z/`; the report’s CSV separates compilation, metadata, storage and path readback. No additional compiler or KVM call is attributed to collection.


The October26 [scope field-table transport/CSVs](../../../archive/experiments/compiler/p-verifier-scope-20261026/current-source/field-transport/analysis.md) finds the same common authority table compressed and copied once per program into a guest. Staging the immutable table once and appending only each program's linked rows reduces eight-root field inputs from 69,118,430 to 8,205,276 compressed bytes. All 15,516 frozen option/name-list records preserve their exact uncompressed authority bytes, and nine actual KVM comparisons preserve outcomes, including the successful load. Keep the common input read-only and preserve the original newline/header composition; this result measures staged data size, not throughput or new admission. Raw evidence is retained, and source/verifier budgets do not change.

The [October26 scope-loader recovery and CSVs](../../../archive/experiments/compiler/p-verifier-scope-20261026/current-source/transport-recovery/analysis.md) locate this pressure inside a guest: the old B consumer expands a complete authority table separately for each program and its console reports repeated `gzip: write: No space left on device`. New files on the host do not update an already imported Python transport. The old finite consumers are stopped, complete archives preserved, and new consumers use the previously verified shared-table transport with identical per-loader bytes and unchanged guest RAM/verifier settings. A/B retain 559 complete records each; their unsaved suffixes remain incomplete. Whole-image preparation workers keep their current compiler work.

The [October26 field-projection controls and CSVs](../../../archive/experiments/compiler/p-verifier-scope-20261026/current-source/field-projection/analysis.md) further reduce loader input while retaining authority: the complete common table is validated before unrelated rows are removed using conservative ELF BTF names, linked rows stay unchanged, and one original row preserves per-record func_info validation. Invalid/unknown input keeps the full table. The existing C binder and 25 fresh KVM loads match prior permissions/outcomes; both frozen lists retain the relevant rows. Eight C roots stage 0.16 MB rather than the previous shared 8.2 MB. This is input reduction, not a verifier budget change or measured throughput/admission gain.

The [October26 packed-record controls and CSVs](../../../archive/experiments/compiler/p-verifier-scope-20261026/current-source/packed-records/analysis.md) locate another guest ENOSPC after field-input reduction: retaining all plain verifier logs until final export fills the output filesystem. Compressing each completed loader triplet immediately and decoding one record at a time preserves the original verifier/log settings. The real admitted control keeps its load outcome; a synthetic KVM writer preserves 3 GiB of log bytes on a 384 MiB filesystem using 3 MiB of storage, with no BPF program loaded in that stress test. Failed archives remain unmeasured, and the recovery reader records their errors while preserving valid complete records.

The [retained-retry follow-up and CSVs](../../../archive/experiments/compiler/p-verifier-scope-20261026/current-source/packed-retries/analysis.md) show why primary-triplet compression alone was incomplete: the frozen loader keeps earlier log-capacity attempts and can repeat their text on stderr. Compress closed retry logs using its close-before-JSON file order, stream stderr into gzip, and retain all diagnostic files in the final bundle. A synthetic KVM fixture preserves all nine GiB across primary/retry/stderr data within384MiB of log storage; the real positive control preserves its admission. These are storage controls, not throughput or scope-option gains.

The [October26 scope serial-export readback/CSVs](../../../archive/experiments/compiler/p-verifier-scope-20261026/current-source/serial-export/analysis.md) repeats the October19 export deadline problem after log-storage repairs: A/B reach result export but fail to deliver complete frames within the existing 1,800-second guest limit. Keep the partial transcripts unmeasured and preserve exact selections for individual retries. Five KVM transport controls find no adopted faster setting: two parent-UART changes give no usable frames, while three complete one-MiB controls retain exact bytes with 129–144 second diagnostic walls. Do not infer faster export or a verifier gain from configured baud values. Compiler preparation, verifier settings and completed exact verdicts stay intact.

The [October26 memory-export controls/CSVs](../../../archive/experiments/compiler/p-verifier-scope-20261026/current-source/memory-export/analysis.md) follow that UART limit. A byte-oriented debug port remains too slow, while a native shared-memory driver prototype exports 24 MiB correctly but is not adopted. WK’s common QMP physical-memory export preserves the same 24 MiB payload, nine actual BPF load outcomes and all nine GiB of synthetic diagnostic bytes. It runs after verification and preserves archive contents. Keep the initial rejected export and the earlier C batch 0149 failures unmeasured; changing a live producer does not repair an already failed receipt. Resume the exact saved cohorts under the tested producer and leave compiler preparation intact. These are transport controls, not an option gain or execution of compiled programs.

The [October27 V repeated-switch trace storage/CSVs](../../../experiments/v-linking/repeated-scale-20261027/analysis.md) records a two-GiB F1 guest running out of filesystem space while retaining plain trace files across seventeen workload windows. Serial reports No space left on device and RT_COMPONENT_ARCHIVE_ERROR 1; no complete archive or entry-state claim survives. The same four-cycle job completes with eight GiB guest RAM, holding all seventeen trace windows until export. Other phase guests remain at two GiB, host memory is checked before each start, and no kernel/verifier/function setting changes. This storage recovery does not repair the first run, establish all-body invocation or isolate a performance delta. The [eight-cycle follow-up and attempts CSV](../../../experiments/v-linking/cpu-migration-scale-20261027/attempts.csv) repeats this at eight GiB: guest writes report ENOSPC after 54 keyboard-ready markers, then archive export fails and the host raises a secondary missing-marker IndexError. The failed transcript and frozen inputs remain; it receives no complete entry-state credit. The identical eight-cycle image/manifest/workload completes with 16 GiB, 32 switches/restores, 1,454,904 entry checks and 33 native matches. Actual available memory is recorded for both starts, and the existing thirteen host controls/twelve frozen source plans remain intact. The larger layout/task run passes 128 cycles and 1,024 tasks with an 8-MiB printk ring and the existing 8192 descriptor limit; no kernel/compiler/verifier limit changes.

The [October28 V raw retirement and CSV](../../../archive/experiments/v-linking/raw-retirement-20261028/analysis.md) delete 103 pushed result directories/archives representing 19.168 GiB, retaining reusable inputs under `/workspaces/v-inputs/`. Three source directories disappear during the inventory and newly created archives appear under the same names: record those missing paths without assigning deletion bytes, then check the archives separately. A slow read-only input walk is interrupted before deletion; cached directory-entry checks replace per-file metadata work. The workspace also expands from 314 to 346 GiB during this interval, so its capacity increase is kept separate from reclaimed raw bytes. One unmatched 126-byte historical receipt remains rather than assuming its analysis was pushed. No compiler, kernel link or KVM run is added.

The October30 Longhorn recovery lost a just-created pointer-cell commit and emptied its publication logs while leaving the source edits. Do not infer durability or publication from an earlier success message after storage recovery. Recommit the owned source edits, retain the empty logs as unavailable evidence, rerun the affected unit/KVM controls and publish the new commit before its parent gitlink. The [pointer-cell PoC](../../../archive/experiments/u-verifier/x4-pointer-globals/analysis.md) records this recovery.

The [October 30 startup source controls](../../../experiments/aot/a3d/rung1/startup-source/analysis.md)
retire saved LTO stages after the configured optimized IR and native object are
captured. Later links consume that native object. Fresh AOT packaging uses the
existing input-retention helper instead of copying each lowered unit. Remove a
previous destination before retaining a new input, so replacing a producer
cannot overwrite another retained inode. Unit controls and real startup AOT
KVM comparison pass; active source compilation and uncited results remain.
The same source compiler now places regenerable extracted copies on node
scratch by default, retaining the configured modules in the workspace. Unique
scratch directories preserve an earlier input when its producer is rerun;
lowered inputs and objects remain durable. Repeated-producer unit controls and
the source-cache startup KVM comparison pass. Completed extraction copies from
the active earlier run were relocated without changing ongoing stage outputs
or deleting raw evidence.

Reusing that one build directory for another prepared image also changed the
compiler pass paths and made a retained-native relink rebuild unused C inputs.
The link still consumed the earlier `native.o`. The shared build now retains
the prepared native frontend and unused prerequisites from its saved link
command, while running final Kbuild stages. GNU Make does not inherit `-o`:
Kbuild's directory-printing re-exec dropped the first attempt's options.
Entering the prepared output directory with `--no-print-directory` avoids
that re-exec. A recursive Make control with failing unused prerequisites and
the actual startup-image KVM comparison pass; the initial rebuild log remains
in the [startup PoC](../../../experiments/aot/a3d/rung1/startup-source/analysis.md).

The central run `20261030T1637Z` exposed a race in that Make fixture: separate
`bzImage` and `vmlinux` goal recipes both copied to `vmlinux` under parallel
make. The isolated before-fix rerun passed, but the central `cp: File exists`
failure remains raw. The fixture now follows Kbuild's `bzImage: vmlinux`
dependency and keeps its failing unused frontend and archive prerequisites.
The focused unit rerun and retained-image Kbuild link pass; the startup PoC
records the paired KVM result.

The rung 1 native-binding refresh found another retained-output trap: replacing
a destination with a temporary hard link to the same inode is a POSIX rename
no-op, so the temporary name still owns the emitted object after normal
retirement. The existing pool preparation now unlinks that temporary name
after replacement. Repeated real-file controls cover copied pools and unchanged
objects; the unchanged control fails before repair, and focused units plus
actual upstream JIT/export KVM pass afterward. Superseded object links were
retired while preserving IR, frozen tools, images and raw results. The
[native-binding PoC](../../../experiments/aot/a3d/rung1/native-asm-bindings/analysis.md)
records the same-inode control and the retirement receipt.

The [runtime-pack correction](../../../experiments/aot/liveaot/current-rungs/analysis.md#retained-memory-by-phase-and-compact-runtime-objects) removes DWARF only from the final packed runtime copy with LLVM objcopy; original compiler/Native/source-copy evidence remains retained. The [November5 retained-component recurrence](../../../experiments/aot/runtime-rungs/retained-components/analysis.md#packed-runtime-delivery-from-completed-composition-2026-11-05) also requires the component producer to use that existing packing path and to publish its runtime-file closure: walking a preparation directory delivers stale raw objects and compiler inputs as well. Focused host and finite global KVM checks pass; the complete guest then exposes a separate extern-section failure before publication. Test the actual loader and cache migration, and compare repeated ELF sections with their link-order targets rather than collapsing them by name. Sampled RSS, kill-instant RSS, configured guest RAM and allocated backing-file bytes are different quantities; missing full-run peaks stay unknown.

The November23 component preparation compressed files based on a misleading
filename: entries.json referenced package.bc, while the selection assumed
load.bc was the consumer input. All 2,605 referenced package files were restored
from their retained zstd bytes, then only unreferenced load IR and unbound object
copies were compressed. Read each actual load_ir/ir and runtime-file reference
before choosing intermediates. The corrected reports retain before/after bytes,
volume space and the original mistaken selection; concurrent writers explain
why volume-space changes differ from per-file changes. See
[retention results](../../../experiments/final-real-applications/retention-20261123/analysis.md).

The November26 W1 unchanged-code control reused an earlier command naming
native-unused-formals.json after that record had been retained as .json.xz.
All1484 member preparations stopped at the missing make prerequisite,while
the collecting job still returned0. A CLI dry-run did not read this input.
The original failed diagnostics were archived before the existing
restore_retained helper decoded the exact659826B record at its named path;
no Native or Source recompilation was needed to restore it. When reusing a
recorded command,read the actual prerequisite representations as well as
the source inputs. The [control record](../../../experiments/usecases/parallel-directory-20261124/closure-port-20261126/native-identity-1802/summary.json)
keeps this input failure separate from the later type/composition verdict.

The corrected W1 control1803 then exposed a distinct path-base defect:its
pointer-field fact file existed relative to the repository,but generated
make interpreted that relative name inside tree/build. Again all1484
stopped before transformation. The existing source_proposal entry now
resolves its three optional fact paths once at the caller boundary,for
both prerequisites and commands. Old failed recipes and logs are archived;
the same retained-input control exercises the fix without a C frontend.
