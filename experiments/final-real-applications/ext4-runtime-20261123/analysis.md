# Retained upstream ext4: runtime attempts and Source record repair

The question is whether the different upstream ext4 implementation can be
loaded, published under the existing compilation/services workload, and
rolled back on the frozen Native and AOT images, followed by two cgroups on
different compositions. Complete functional publication/rollback and two-cgroup
runs have since passed: Native2381/2384 and2385,AOT2394 and2400,with
retained reports below. Later2472 exposed the stored-callback retirement gap;
that release-path property remains open despite the clean functional runs.

The images are c6426300d8, with 2048MiB and four vCPUs on host pool0–3.
The per-file upstream selection and image headers/data are retained. Job2308
finished the 692-component preparation with842 entry objects, zero candidate
producer failures and zero native exceptions; executable sections total
47,831,792B. The reused baseline has840 entries and two historical producer
failures. Production counts establish available inputs, not live publication.

| Completed attempt | Native | AOT |
| --- | ---: | ---: |
| Initial prepare/execution input-path collision, before guest startup |2335|2336|
| Guest without an inner-loader serial copy:600s console inactivity, no final guest export |2341|2342|
| Guest with stage and original loader log copies |2344|2345|
| Trusted programs in the last completed inner load receipt |582|558|
| Inner publication shell status |137|137|
| Entry links / operation maps published |0 /0|0 /0|

Both diagnostic kernels explicitly OOM-kill image-link before publication.
Native records707,384KiB anonymous RSS for the killed loader and155,503
unreclaimable slab pages; AOT records694,984KiB and153,012 pages. Each page
is4096B in these guests. Both mount the data disk and finish service warmup.
No ext4 version is shown serving an application or rolling back. The last
partial publication.json says returncode0 because it was written after an
earlier successful individual load; its publication_attempted=false and the
process's137 status are essential. The changing pipeline_bug counts printed
while objects remain unloaded are intermediate ledger states, not final
verifier or compiler refusals. Execution tier is trusted.

The complete128 exported guest files per diagnostic arm, kernel logs,
partial transactions, scripts, host input records, queue receipts and full
logs are in oom-2344/oom-2345. Old2341/2342 guest output was not exported;
only its retained serial, command, input and memory records are available in
incomplete-2341-2342. No missing output is represented as a successful arm.

The controller previously released clients-go only inside the publication's
child. If publication failed first, workers waited forever. It now releases
them after the loader returns as well, preserving the failing publication
status. Such subsequent work is an image-version control and supplies no
published-version timings. Diagnostic logging is opt-in, leaving the original
loader arguments intact; original queued scoped commands remain unchanged.

The diagnostic LLVM plus three-service combination also OOM-killed cc1plus
after the loader had died and the loaded-program slab had been released.
That combination lacks a usable baseline in this memory setting. The next
run uses the already retained2114/2115 libbpf compilation plus services
workload, with the same2GiB/four CPUs and original service parameters.
The version holder now waits for both the build and all three client windows,
so a short compilation cannot withdraw a version before a30s service window
ends. Earlier LLVM outcomes remain fully retained.

A concrete Source serialization defect contributes to loader memory use.
Representative bound-0.o contains21,002 KOperation symbolic records for211
distinct mappings, taking734,968B. Identical mappings from linked Source units
were emitted repeatedly. The frozen loader copies this entire section per
object and retains it until transaction cleanup. Its code already frees the
libbpf object and raw ELF after each load, so those resources are not being
incorrectly blamed for retained copies.

The existing runtime-object packer now serializes each identical
(id,name) pair once in original first-occurrence order. Different mappings
remain, including conflicting names for the same ID. The frozen loader,
its input format, BPF instruction bytes, BTF, relocations and component
bindings are kept. The pack job reports byte comparisons for every other
section and semantic symbol/mapping comparisons over all842 objects. The
original compiler objects and pre-pack transaction maps remain retained.
No image, Native, backend, verifier, JIT or application binary is rebuilt.
The existing focused test2346 passed, including an intentionally conflicting
mapping and unchanged code/BTF checks; this is not guest publication evidence.

The packed AOT attempt2349 loaded835 programs and published/restored795
entries plus36 operation maps, with zero publication/restoration errors.
All three30s service workers, four phase byte/integrity checks and
pg_amcheck returned zero. The libbpf compilation returned zero and produced
a valid ELF in18.602615352s. Seven object loads returned ENOENT for absent
zero-sized source-private lock keys: ext4_percpu_param_init.__key (two
objects), pagecache_init.__key, init_once.__key, init_completion.__key,
ext4_mb_add_groupinfo.__key and ext4_es_register_shrinker.__key. The final
transaction returncode is-2 and the wrapper fails. These outcomes establish
partial publication under real applications, with rollback; they do not
establish a complete successful842-object replacement. Full guest outputs
are retained in packed-2349.

Native2348 instead faults after publication at BPF__es_tree_search+0xe,
with a zero first argument. The native ext4_es_cache_extent caller passes
the root node value; Source __es_tree_search first dereferences a root
pointer. Retained Native disassembly tests the incoming value for zero
before accessing it. Diagnostic2364 consumes only retained Source IR and
runs the existing declaration-witness adapter followed by ordinary LLVM
cgscc(argpromotion): LLVM moves the root load into the caller and gives
the callee the node value, reproducing this exact physical distinction.
The image's pre-LTO IR still has the pointer ABI. This identifies an
unhandled post-LTO Native entry ABI, rather than a required application or
kernel rebuild. The diagnostic changes no production input and does not
qualify a repair; both source and promoted IR and Native disassembly are
retained in abi-2364. Native2348 has no complete guest export; its original
serial and launch records remain in packed-2348. Native is not rerun with
the same known-faulting input.

Historical status at2355 (superseded by the later functional runs below):
the standalone VERIFY result then remained0 discharged /80 open pending its
review. Its capture handoff has arrived:2353/2354 collect exposed inventories
on the proven virtio-net arms;2355 attempted the AOT ext4 scoped arm and
has an incomplete guest, not a rollback receipt. These records supply no
coherent full reference census or saved inverse journal. Two clean ext4
compositions and the complete package were still open at2355. Paper files remain
untouched.


Post-LTO control2365 now directly confirms the promoted %.0.val argument
in the retained build/vmlinux.o.0.5.precodegen.bc, as well as the moved
caller load. No compilation produced this evidence. The Source pre-LTO
prototype alone was insufficient to describe the actual Native entry.
Control2366 also identifies why one absent-key family survived into Source:
ext4_es_register_shrinker passes four zero-sized lock_class_key addresses
to __percpu_counter_init_many. The retained Native post-LTO calls use
nonnull poison for that fifth argument, and the actual callee declaration
marks it nocapture readnone. It is an unused argument in this configured
image. This is concrete optimizer evidence, not permission to manufacture
an arbitrary Native address or silently omit the failed objects. The other
six object errors remain in the original receipt.

The next focused qualification reuses2365's already projected whole-TU IR
and the existing Source producer for __es_tree_search plus its caller,
before changing a whole upstream package. It compiles new component BPF
only, with the retained frontend result and frozen backend/loader/image.
The planned additional96MiB comes from the49.8MB retained full-TU producer
and the smaller two-root cut. Its disk before/after and actual entries are
reported by the qualification job, rather than presuming a guest repair.


Focused Native guest2368 passed: both projected entry programs loaded
trusted and published/restored, transaction/load/publication/restoration
errors0; four phase byte checks and pg_amcheck0. The same libbpf workload
built a valid ELF in17.215468140s. Three service workers completed, with no
BUG/Oops/OOM marker in the retained kernel log. Full receipts and guest
outputs are in abi-native-2368. This qualifies the Native pointer-argument
projection on this two-root cut under the real workload; all842-entry
publication and simultaneous full ext4 compositions remain separate work.
The next Source adapter reads actual unused formal values once from the
retained Native post-LTO module and applies ordinary poison substitution
only at external calls of the same physical LLVM prototype, removing the
obsolete noundef attribute as LLVM IPO does. Source-defined replacement
bodies keep their own behavior. The frozen Native/kernel/loader are untouched.


Native unused-formal guest2371 passed: the ext4_es_register_shrinker entry
loaded trusted and published/restored, with zero load/publication/restoration
errors. All four phase byte checks, the three service workers and pg_amcheck
returned0, with no kernel BUG/Oops/OOM marker. libbpf compiled and validated
its ELF in17.998643350s. Full results are in unused-formals-native-2371 and
focused-results.csv. Together with2368, this supports applying the two
compiler-ABI corrections through the shared Source producer; it still
establishes only the focused cuts, not full upstream ext4 publication.

Job2372 retained all692 completed candidate load-IR files as zstd:
4,818,468,764B became1,902,405,756B, with decoded input bytes retained.
The next preparation reuses the captured C frontend and per-file release
selection, applies the Native entry ABI and unused-formal observations before
unit extraction, then uses the existing compiler/target binder. It does not
compile C or rebuild the frozen kernel/backend/JIT/verifier/loader. Source
workers use24 host cores; guest settings remain unchanged. Streaming retention
compresses each completed IR/object, and target binding restores/compresses
one shared-IR group at a time. A retry keeps the current compressed bytes at
the canonical IR name and archives the preceding bytes; the existing focused
test includes a two-version restoration control. Preparation estimates2GiB
additional persistent space from the retained component, IR and object sizes;
extra compression of closed archives precedes the preparation for peak space.


## Full Native preparation and runtime

Job2376 completed the same692-component upstream selection with842 entry
objects, zero producer failures and zero backend native exceptions. All34
C frontends were reused; Native ABI projection and69 unused-argument
substitutions precede extraction. Executable sections total47,910,160B.
The reused baseline still has840 entries/two historical producer errors.
The Source preparation took785s; it is not a workload timing. Actual disk
growth was6,750,568,448B against the2GiB estimate, after closed-archive
compression2374 made room. The unchanged image and Native were not rebuilt.
producer-2376 contains the exact records and before/after volume sizes.

The first runtime2377 was stopped before publication when inspection found
that target rebinding had bypassed runtime packing and restored the duplicate
KOperation records. Its partial serial has no BUG/Oops/OOM; all owned QEMU
and wrapper processes were terminated, with the serial retained. This is a
canceled attempt, not another ABI failure. Metadata-only2378 repacked all842
objects:25,358,540 records became177,518;887,419,377B became6,211,590B.
Mappings, executable/other ELF sections and semantic symbols all compare
unchanged. Target binding now always finishes through the shared runtime
packer. Existing focused test2379 passed1/.33s. No code generation was
repeated for this packing fix.

Captured runtime2380 loaded the package and its live ENTRY link exposed614
text members and36 operations IDs. The published phase byte checks passed,
and libbpf produced a valid ELF in30.213848481s. The holder was subsequently
OOM-killed, shell137, so cleanup/rollback did not complete as an ordinary
successful transaction. Its root publication.json is the earlier load
checkpoint with publication_attempted=false, not a successful final receipt.
The full guest/kernel/capture outputs are in captured-2380. The OOM records
34,556KiB loader anonymous RSS,200,013 unreclaimable slab pages,681,844KiB
unevictable pages and160,036KiB shmem. In particular each captured transaction
copy is95,015,944B uncompressed. No capture-induced memory pressure is
reclassified as an implementation success or ignored failure.

The capture tool now streams immutable proc/BTF/receipt reads into gzip,
preserving every byte and command/error record instead of duplicating large
receipts in Python memory and the guest filesystem. Filenames/indexes name
the compressed record; the host export can add another gzip transport layer.
The existing measurement-I/O node2383 passed1/2.81s, including a byte-exact
fixture receipt roundtrip and absence of host proc reads. Its earlier2382
failure was a test-fixture local import, retained with the failed result.
Neither the2GiB budget nor the workload changed. Streamed capture2384 is a
separate real guest after the no-capture control.

Native runtime2381, with inventory capture disabled, completed cleanly on
the same frozen c6426300d8/2GiB/four vCPUs and the same services/libbpf inputs.
All842 entry programs loaded trusted;800 entries and36 operation maps were
published and restored, with zero load/publication/restoration errors and
zero final pipeline findings. Four phase byte checks, pg_amcheck and all
three service workers returned0; kernel BUG/Oops/OOM markers are absent.
libbpf compiled and validated its ELF in14.725258290s. Full results are in
native-2381 and whole-native-results.csv. These are functional runtime
results; the single window is not a paired throughput gain. Three read-only
pre-publication HMP observations (12 vCPU samples) found9 default_idle,
2 insn_decode and1 entry_call_scan_range, naming active frozen-kernel
publication work; they neither establish a hang nor measure an all-CPU pause.

The exact binding inventory has614 text targets and186 operations methods.
Another42 programs have neither binding:12 belong to freed init text,
30 are live symbols. Of the latter,29 are supplemental page-cache roots and
init_once.20843 is the inode constructor. Whole-call-surface coverage is not
inferred from object loading or ELF symbol presence; the producer table and
actual800-entry receipt remain distinct facts. Two cgroups on different
compositions and a matching AOT package remain the next runtime work.

The two native-2381 switch JSON records are stored as .json.gz for Git
transport; decompression restores their full original bytes.

Streamed capture2384 completed on the same frozen Native image and2GiB
guest:842 actual trusted loads,800 entries and36 operation maps published
and restored, all transaction errors0 and final pipeline findings0.
All four phase byte checks, three service workers and pg_amcheck returned0;
the latter checked279 relations/3339 pages. Kernel BUG/Oops/OOM counts are0.
The libbpf build produced a valid ELF in21.914723109s. This remains a
functional capture run rather than a paired performance comparison.

captured-2384/run-output.tar.gz contains the full guest export, including
before/live/rollback inventories, BTF, original read indexes, partial checker
inputs and final receipt. Tar member names preserve the guest paths; streamed source reads end .gz
inside that archive. The separately extracted host run/ adds a transport
gzip layer, so those same files end .gz.gz there.
The standalone capture-index.csv.gz records380/3391/2658 reads and14/13/36
errors at before/live/rollback. All63 errors remain evidence, including
objects which disappeared after detach; endpoint sweeps are not a coherent
prepare/commit snapshot. The final receipt and exposed inventories do not
create the frozen image's missing full reference/inverse-journal records.
Worker CC/LD/AR are0/0/0; the experiment invoked no make or image build.

The next Native two-cgroup run is2385. Before an AOT-compatible component
overwrites this producer directory, --retain-runtime-package preserves the
measured runtime objects and metadata by copying, rebases their files map,
and retains closed final IR through immutable inode links. It compiles
nothing. Old completed component bitcode retention2386 reduced logical
bytes3,154,906,844 to1,603,108,191. Recompression2387 is using the existing
parallel level19 path on closed ext4 IR to fit the next preparation below
90 percent volume use; its final size is still pending. The preceding full
preparation added6,750,568,448 bytes, so its old2GiB estimate is superseded
by a7GiB estimate for the next one.

Native scoped2385 completed:one live kernel rule,842 trusted programs,800
entries/36 operation maps published and restored,all errors0. Actual live
proc records put nginx PIDs97/99/100/101/102 in nginx-selected (inode13),
and105/107/108/109/110 in nginx-peer (inode28); the rule uses the selected
group. Redis stays outside that selected cgroup, while exercising the shared
ext4 disk with AOF writes and replication. All HTTP payload/connection
checks and4000 Redis keys matched, and requests continued after rollback.
The30s live window gave selected HTTP3021.9 requests/s,p99 3.859565ms;peer
HTTP3029.566667 requests/s,p99 3.824747ms;Redis3689.733333 SET/s,p99
3.699347ms. These are one scoped window,not a paired implementation gain.
Host load1 reached24.33;run-queue wait was unavailable. Observed link-create
wall time377.991ms is not an all-CPU stop;largest response gaps across the
whole cold-load/switch interval were2265.164514/2300.563371/2994.670647ms
for selected HTTP/peer HTTP/Redis. Before/live/rollback inventories recorded
345/3374/6417 reads and1/1/16 errors. Full guest archive and detailed data
are in scoped-2385;2389 separately observes the actual ext4_file_read_iter
JIT body under the same workload rather than inferring hits from policy.

Native runtime inputs2388 retain1687 file-map inputs (byte differences0),
842 rebased entry records,747 pool sidecars and692 final-IR inode links.
The runtime-inputs.tar.gz.part-* sequence exports the actual object/BTF and metadata inputs
through Git;the IR itself remains on phobos. It includes original metadata
for comparison and the rebased files.json for replay. No image/source tree
was copied. The20-arm Native paired-command preview also exposed an
experiment-wrapper omission:run_pairs discarded --workload-disk and scope
options. Forwarding those options preserves the requested ext4 workload;
the previous virtio pairs did not request them and are unchanged.

Body-observer2389 did not boot:the QEMU Unix-domain debugger socket path
exceeded108 bytes. body-launch-2389 preserves its actual error;no execution
claim follows. The existing optional observer now uses a short temporary
socket directory;2390 is the separately dry-run retry with identical
workload and target. Native ten-pair job2391 depends on retention2387;the
AOT preparation preview is ready with7GiB estimate,awaiting actual space.

The coordinator17:35 instruction fixes the deciding ext4 comparison to the
same compilation plus services workload as2381. Queued network-only2391
has been held before execution;its command remains recorded and is not a
compilation comparison. The existing application controller now alternates
image/upstream arms with its original libbpf build,nginx,Redis,PostgreSQL,
warmups,client counts,guest memory and pinning. Native/AOT plans each have
20 dry-run arms,with package publication in ten and the same compilation
data disk and map_create holder in both variants. Actual image/upstream
Native scripts also passed shell syntax generation. Neither paired job is
submitted until the complete AOT qualification finishes. Large duplicated
host receipt mirrors use gzip;the original full guest receipt remains raw.

The seven AOT2349 failures are named in aot-zero-key-objects.csv:ext4_get_tree,
pagecache_init,init_once.20843,ext4_register_sysfs,ext4_percpu_param_init,
ext4_mb_add_groupinfo,ext4_es_register_shrinker. They import six distinct
zero-size lock-key names (the percpu key appears in two objects). Native
post-LTO formal records already show __percpu_counter_init_many.arg4,
__init_rwsem.arg1/arg2,and __init_waitqueue_head.arg1/arg2 unused. The AOT
preparation uses these generic unchanged-callee observations without Native
entry projection. Actual AOT replay of all seven and full applications is
still pending;Native success alone is not its verdict.

Retention2392 preserved46128 closed old experiment records/data disks as
zstd:10,798,213,975 to925,909,616 logical bytes;volume availability increased
from52,668,993,536 to62,504,538,112 bytes during the job. The file-level
original/retained paths and all codec counts are in retention-2392;no raw
data was deleted. This root is separate from active ext4/NIC/workload inputs.
At AOT2393 submission,used bytes were477,459,939,328 of539,980,652,544.
The7GiB estimate leaves1,006,455,193 bytes below90percent. Job2393 depends
on closed-IR recompression2387 and finished retention2392,then reuses the
same34 captured frontends and692-component catalog in the same output
directory. Native measured inputs stay in their retained replay directory.

AOT producer2393 completed on the original34 captured frontends and692
components:842 entries/objects,0 producer failures,0 native exceptions,
47,826,944 executable bytes. Native entry projection is false;all69
unused-formal substitutions and their caller/callee/argument/unit records
are retained in producer-2393. These include pagecache_init waitqueue
arguments,init_once rwsem arguments,and ext4_register_sysfs swait arguments
beside the percpu-counter class. C frontend/image/Native/backend/JIT/loader
build invocations are0;its worker CC/LD/AR counts are0/0/0.

The preparation added5,371,301,888 volume bytes against the7GiB estimate,
ending with482,962,812,928 used of539,980,652,544 bytes(below90percent).
Recompression2387 completed too:32,640,256,492 to31,316,219,582 logical
bytes;its concurrent volume change includes2392 and is not counted again
as independent savings. Full AOT compilation/services runtime2394 has
passed actual script generation and CLI dry-run and is now running. All
seven old lock-key loads,whole publication/rollback,bytes and pg_amcheck
still await that guest;producer success alone is not an AOT runtime result.

Native body observer2390 completed with842 trusted loads,800 entries/36
operation maps published and restored,transaction errors0 and clean kernel
BUG/Oops/OOM counts. The same continuing HTTP connections and4000 Redis
keys passed. One hardware stop is inside the loaded ext4_file_read_iter
JIT body,at its armed entry,in actual nginx task PID/TGID101. This is an
untimed debugger observation,retained with complete raw packets in
body-2390;its timings are not part of the paired cohort. The run records
selected/peer masters99/107,but its child proc snapshots did not enumerate
workers. It therefore does not independently join PID101 to a cgroup or
establish an all-peer zero-hit count;2385 retains the separate actual
cgroup inventories and policy evidence.

Full AOT2394 completed cleanly on the same frozen image,2GiB/four vCPUs
and original compilation plus services workload. All842 programs loaded
trusted;800 entries and36 operation maps were published and restored.
Transaction/publication/restoration errors and final pipeline findings
are0. The seven old2349 lock-key failures now each have an actual successful
load and program ID in aot-zero-key-objects.csv;there are no missing kernel
symbol diagnostics. All four phase byte checks,three service workers and
pg_amcheck returned0;kernel BUG/Oops/OOM markers are absent. libbpf built
and validated its ELF in17.551505080s. This is one functional window,not
a paired implementation gain. Actual normal-verified programs are0 and
trusted programs842;the function-copy ledger's labels are not a proof.

The complete guest capture archive,original indexes,final receipt/logs and
KVM records are in aot-2394. Before/live/rollback sweeps have373/3384/2326
reads and10/13/9 errors (6083 reads/32 errors overall). Missing files and
retired objects remain reported errors;no coherent snapshot or complete
reference/inverse-journal inventory is invented. Worker CC/LD/AR are0/0/0.
The Native and AOT ABI packages now both have complete real compilation/
services lifecycle results. Retention2395 will preserve the actual AOT
inputs for replay/VERIFY before the two independent ten-pair cohorts.

Retention2395 copied1687 actual AOT runtime-map inputs with byte differences0,
plus rebased entries/pool sidecars and692 final-IR inode links. The three
aot-runtime-inputs-2395/runtime-inputs.tar.gz.part-* files export runtime
objects/BTF/plans and original/rebased metadata for VERIFY;IR remains on
phobos. A first archive command reported only directory-mtime change
because its output was inside that directory;that archive remains raw.
The delivered archive was regenerated with output outside the input tree
and completed0. No raw bytes were deleted.

Native2396 and AOT2397 now each run ten alternating image/upstream windows
using the original libbpf compile plus nginx/Redis/PostgreSQL workloads and
retained matching ABI packages. Both cohorts log host load and per-vCPU
run-queue wait per arm,with no outlier exclusion. They run in the existing
shared queue;host contention is a measured limitation of the comparisons.
Their first image controls completed with valid ELF,all four byte checks
and pg_amcheck0;full ten-pair results remain pending. AOT two-cgroup2400
is queued after both cohorts,with byte checks,exposed scope capture and an
untimed actual-body observation in the same guest. Native2385/2390 records
remain separate from these timing cohorts.

## Completed AOT ten-pair cohort 2397

AOT2397 finished twenty guest arms and ten alternating image/upstream pairs,
all clean. Each upstream arm loads842 trusted programs and publishes/restores
800 entries plus36 operation maps with zero transaction or pipeline errors.
All80 phase byte checks,20 builds/ELF validations,20 pg_amcheck checks and60
service workers complete0;the20 captured kernels have no BUG/Oops/OOM marker.
The [paired report](paired-aot-2397/analysis.md) retains full receipts,
per-arm validation,host/memory tables,all windows and all pair ranges.

Median paired upstream/image ratios are build time1.007918,nginx throughput
0.904079/p991.391724,Pg throughput0.964495/p991.031322. Redis SET/GET
throughput ratios are0.996952/0.964708. Host contention remains substantial
and differs per arm;no isolated implementation gain is inferred. Native2396
is still running,so its ten-pair result remains pending.

These compilation/services windows do not measure switching pause. Separate
one-window Native/AOT global HTTP/Redis observations are prepared using the
existing byte-checked observer and retained packages,after2400 and baseline
IR compression2408. They report publication/detach syscall wall time and
full-window response gaps,not an isolated all-CPU pause or new compilation
performance pairs. ROS2 qualification2406/2407 is held unstarted until these
priority1 observations finish;M10 remains held. All frozen parts stay built.

## Both image cohorts complete; same-guest AOT composition witness

Native2396 also completes20 arms/10 pairs. Its80 byte checks,20 ELF/builds,
20 pg_amcheck checks and60 service workers all return0;each upstream
transaction publishes/restores800 entries and36 maps with842 trusted loads
and0 verified. [Native report](paired-native-2396/analysis.md) and
paired-comparisons.csv retain both cohorts and every range. Native/AOT
median within-pair upstream/image ratios are:

| Metric | Native | AOT |
|---|---:|---:|
| Build seconds |0.938852|1.007918|
| nginx requests/s |0.981927|0.904079|
| nginx p99 |0.876086|1.391724|
| Redis SET requests/s |2.268684|0.996952|
| Redis GET requests/s |2.569753|0.964708|
| PostgreSQL TPS |0.948201|0.964495|
| PostgreSQL p99 |1.038898|1.031322|

Host contention differs sharply,especially Native image/upstream median
summed vCPU wait347.773/49.771s. These are measured differences,not an
isolated implementation speedup. All40 windows and20 pairs are retained.

AOT2400 completes the two-cgroup functional window and joins the actual
ext4_file_read_iter JIT hit in nginx PID101 to that same guest's selected
cgroup13. The peer cgroup is28;the live four-instruction policy calls
bpf_kernel_rule_cgroup_under with selector13. Both applications retain
their bytes/connections,and4000 Redis keys match. The full receipt again
has842 trusted loads,800/36 publication/restoration,and all errors0.
[Scope/body evidence](scoped-aot-2400/analysis.md) includes full guest
capture and actual memberships,policy,link and RSP records. Its12104
inventory reads include36 explicit errors and are asynchronous. VERIFY can
consume these inputs;this report does not discharge its reference/journal
obligations or claim exhaustive zero-peer execution. Debugger/capture
timings are excluded from performance. Global gap windows2410/2411 remain
the next runtime measurement.

Disk headroom is now based on actual launch payload size. Baseline
retention2408 was advanced after both paired cohorts ended,when2400's
843MiB staging pushed usage above90%. It retains1.834GB in0.754GB.
Further closed candidate IR2414 retains1.875GB in0.775GB;closed old AOT/
Native payloads2415/2416 retain0.878/0.588GB in0.699/0.528GB. All decoded
raw bytes remain. The current successful guest already retired its launch
cache,so2417 selects0 files. These jobs start no guest or build. Loop
metadata pack2405 completes740 objects with code/BTF/other sections,symbols
and unique mappings unchanged;only duplicate symbolic metadata is reduced.
No frozen binary is rebuilt. The volume again has space below90% for the
two pending observations. Actual before/after records are exported.

## Global switching windows after the ten-pair cohorts

AOT 2411 completed with 842 trusted programs, 800 entries/36 operations maps
published and restored, all transaction errors zero and 4,000 Redis keys
matching. Publication syscall wall time was 753.825 ms; detach/close 0.007 ms.
The full switching window's maximum HTTP selected/peer response gaps were
372.219428/372.412855 ms, Redis 258.951673 ms; host load1 peaked at18.38.
Cold loading and host scheduling belong to these windows; these values are
not all-CPU stop times. Full receipts/guest/host evidence is in
[global-gap-aot-2411](global-gap-aot-2411/). This older observer has no
pinning.json; the export explicitly records that absence.

Native 2410 faulted in the upstream Source version's metadata-write path
while Redis AOF called fdatasync. The [retained IR and diagnosis](native-writer-abi-20261123/analysis.md)
identify an argument-promoted Native entry that the Source producer failed
to match. Thus the prior clean compilation/service windows do not establish
all-path functional equivalence; no rollback or Native gap is claimed for2410.
