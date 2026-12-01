# Per-process database policies for conflicting SQLite workloads

The fresh32-block confirmation passes usefulness experiment2 for the declared
policy catalogue: eager mapping for the scan client and unchanged mapping for
the lookup client beats every measured fixed global choice in both independent
KVM replicas. Median pair completion falls5.58%/6.35% against the best global
choice; all six paired-bootstrap95% intervals stay below parity. This is one
memory-policy usefulness case on the real mmap entry,with zero new linked names.
[Final confirmation](#fresh-32-block-confirmation-passes-the-declared-catalogue),
[acceptance scope](data/profile-confirm-acceptance.csv).

The earlier profiles and failed ten-block confidence check remain below,with
all their observations. Their failures are not replaced by the successful fresh
confirmation. General PoCs5/6 and zero total call overhead remain unestablished.


Two verified versions of the real Linux mmap syscall coexist for two SQLite
clients sharing one immutable database inode and page cache. The new generic
compiler mode accepts a pure policy whose return leaves are constants within
a declared bit mask, then ORs that payload into one existing scalar argument.
For this experiment only MAP_POPULATE (0x8000) may be added, and the source
policy emits it only for PROT_READ/MAP_SHARED requests. All other flags,
permissions, addresses, lengths, file descriptors and offsets remain unchanged.
The original Linux validation, locking, mapping and population paths execute.
[Policy](policies.c), [compiler](../../../tools/componentizer/component_link/call_argument_policy.cpp).

The 19 host compiler controls pass: five accepts and fourteen refusals,
including out-of-mask MAP_PRIVATE, dynamic/arithmetic output, writes, calls,
loops, undefined values and unsafe arithmetic. This is a compiler interface
check; the existing kernel still verifies every complete actual program.
Both real mmap versions load in KVM without a kernel, verifier, budget, JIT
or KOperation change. [Controls](data/compiler-controls.csv),
[actual admissions](data/profile-A-admission.csv).

The final functional guest passes 42 shared-state/lifetime observations.
Both clients open the same read-only file inode; live file aliases and SQLite
connections survive version changes; an invalid selector returns EBADF before
a fresh query; VMA protection splits restore, queries retain exact values, and
both loaded graphs retire. Twenty per-cell tracing rows prove exactly forty
calls through the selected compiled versions: in the mixed cell, eight scan
mmap calls use the eager root and two lookup calls use the unchanged root.
No call enters the other root in that cell. The two job intervals overlap.
[Compatibility observations](data/profile-A-compatibility.csv),
[routing](data/profile-A-routing.csv), [graph retirement](data/profile-A-graph-retirement.csv).

## Useful work and the negative result

The unmodified installed SQLite 3.45.1 library serves a 53,833,728-byte database
of 131,072 records, each with a 384-byte payload. A scan request opens a read-only
connection, scans every record and checks its exact sum/count, then closes.
A one-shot indexed request opens, queries a deterministic key, checks its exact
value and closes. This represents short-lived connections, not a tuned persistent
server. The kernel lacks FILE_LOCKING; the clients use unix-none with an immutable
read-only URI. No concurrent database writer or storage-device result is claimed.
The file bytes remain SHA256-identical before and after every guest.

Native-only calibration fixes eight scan requests and 305 lookup requests
before policy cost measurement. The same frozen application binary runs in
separate native and compiled KVM boots. Ten balanced-order compiled blocks
exercise native/native, unchanged/unchanged, eager/eager, eager/unchanged and
unchanged/eager. CPUs swap between the clients; each recorded job stays on its
assigned guest CPU. All 120 cost job rows and 60 pairs have correct queries,
checksums, zero selection/errors and overlapping execution intervals.
Tracing occurs only in the separate functional guest.
[Application samples](data/profile-A-applications.csv),
[pairs](data/profile-A-pairs.csv), [summaries](data/profile-A-summary.csv).

| Assignment in the compiled guest | Median pair completion |
|---|---:|
| Native global |160.04 ms|
| Unchanged compiled global |167.97 ms|
| Eager global |471.94 ms|
| Eager scan / unchanged lookup |164.81 ms|
| Unchanged scan / eager lookup |479.96 ms|

The separate native boot's median is 165.98 ms. **Usefulness experiment 2 is
not accepted for this profile:** per-process selection does not beat the native
global choice, and eager population is not established as the scan's best
policy. Its much larger lookup fault count and completion time do not establish
a conflicting optimum by themselves. No per-call latency study ran; these are
complete application-job intervals and pair completion times.

The next declared profile has 16,384 records with 3,500-byte payloads. It reduces
SQL row-processing work while retaining a similar mapped-file footprint. This
will test the hypothesis that the first profile's row work hides any saved fault
transitions. Its native-only calibration and subsequent cost samples will be
separate; neither this failed profile nor its frozen counts will be overwritten.

## Compatibility scope and costs

Representation is unchanged. The compiler preserves every bit except the
explicitly admitted addition and preserves every other native call argument.
The policy owns no state, pointer, lock, reference, callback or lifetime.
Linux's original read-only shared mapping, page-fault and prefault operations
own the VMA/PTE/file transitions and their lock order. Existing graph leases
hold code, and self-selection occurs at a native bpf boundary between mapping
calls. Runtime observations check the named inode, read-only mode, committed
alias bytes, split/restore, query values, failed selection and final retirement.
Population may change residency, fault accounting and resource consumption;
those are the intended policy effects. File contents and access permissions
must stay common. These checks cover this synchronous read-only scenario.
Arbitrary writers, worker/IRQ-selected code, two different stateful allocators,
layout migration and effect undo remain outside it. PoCs5/6 remain unaccepted.

The actual JIT roots contain 84 instructions/348 bytes unchanged and 99/393
eager; the native mmap wrapper has 14/59 and do_syscall_64 has152/616.
The policy adds code to the function. The existing task-table load/indirect
selection remains; zero total call overhead is not established. No new hot
framework instruction is introduced. [Decoded code](data/profile-A-instructions.csv),
[counts](data/profile-A-code-counts.csv).

This adds versions of an already counted function and zero linked names. The
common cohort remains2,477 (2,432 outside L1,45 L1), scheduler272 and canonical
BusyBox149/1,012. The independently committed union is read back with its source
commit in [headline scopes](data/linked-headline.csv); it is not one active
cohort and other workstreams' additions are not attributed to this policy.

Raw: results/rt-policy-conflict-20261017-01/. The three primary guests are
native-cost, compiled-cost and functional-final. The calibration and earlier
functional guest use the separately retained initial controller and receive no
benefit credit. [Actual images](data/profile-A-images.csv) and
[exact source, binary, database, library and output archives](data/profile-A-archives.csv)
retain the LLVM18.1.3/native-library identities and the unchanged task image.
Official SQLite public headers come from the retained 3.45.1 amalgamation ZIP;
the engine is the unmodified system shared library, not rebuilt engine code.
Owned completed duplicates retire after this evidence is pushed; at most two
RT build roots remain. No whole-image compiler/admission batch ran.

## Larger-record profile: retain the failed criterion and repair the harness

Profile B uses 16,384 records with 3,500-byte payloads in a 67,268,608-byte
immutable database. A separate native calibration fixes eight scans and100
one-shot indexed requests. Before either compiled cost boot, each worker now
performs the same unmeasured native warm-up; each complete comparison block
keeps each worker on one guest CPU and swaps CPUs on the next block. The
parameterized controller is identical across all three primary cost boots.
The two kernel objects and authority table are byte-identical to profile A.
[Object comparison](data/kernel-versions-unchanged.csv),
[job samples](data/profile-B-applications.csv), [pairs](data/profile-B-pairs.csv),
[actual process groups](data/profile-B-groups.csv), [native warm-up](data/profile-B-warmup.csv).

| Assignment | Replica B1 median pair completion | Replica B2 |
|---|---:|---:|
| Native global |42.01 ms|42.00 ms|
| Unchanged compiled global |43.96 ms|43.97 ms|
| Eager global |206.04 ms|204.04 ms|
| Eager scan / unchanged lookup |43.93 ms|40.00 ms|
| Unchanged scan / eager lookup |203.94 ms|199.94 ms|

The separately booted native median is46.01ms. **The declared usefulness
criterion fails:** the mixed assignment does not beat the native global choice
in both independent compiled boots. All220 timed job rows and110 pairs retain
correct query results, checksums and overlapping job intervals. The final
functional guest passes42 state/selector/lifetime observations and forty exact
per-cell routed calls, but its short mixed-job cell does not overlap: the
recorded overlap is-3.567ms. This is an additional execution-scope failure,
not a successful concurrent-routing observation. All other data remain retained.
[Summary/failed overlap](data/profile-B-summary.csv),
[compatibility](data/profile-B-compatibility.csv),
[routing](data/profile-B-routing.csv), [graph retirement](data/profile-B-retirement.csv).

Code inspection identifies `usleep(50)` in both the workers' timed start gate
and the parent's completion poll. Requested50microseconds does not establish
actual wake-up resolution. Retained timestamps show median start waits of
3.889/3.861ms and completion waits of1.291/1.828ms in B1/B2. Those waits are
larger than the policy difference: the mixed scan itself takes36.25/35.90ms,
versus39.26/38.77ms under native-global in the same boots. These secondary
application intervals do not retroactively satisfy the failed primary metric.
[Measured polling overhead](data/profile-B-polling-overhead.csv).

The next run will replace timed polling with blocking native pipe messages for
selection-ready, start and completion. It keeps the same database, work counts,
kernel objects, comparison cells and parent wall metric, with two newly matched
compiled boots plus a separately matched native boot. The functional run will
use the full100 lookup requests so its concurrent-routing claim is checked at
the same work size. This is a harness correction before claiming benefit;
no native/compiled policy is changed or prior failed sample removed.

The un-warmed native B setup and calibration use a separately archived earlier
controller and receive no primary benefit credit. [Exact B inputs/outputs/setup](data/profile-B-archives.csv)
retain those diagnostic versions separately. [Images](data/profile-B-images.csv).
All reads still share the same immutable inode/page cache; the first profile's
compatibility limits remain, and PoCs5/6 stay unaccepted. No new linked name
or per-call latency distribution is claimed.

After5fd0b5f4d was pushed, [profile-A retirement](data/profile-A-retirement.csv)
removed163 completed input/raw/build duplicate files,58,048,512 allocated bytes.
All ten retained archive/base-component/image paths stayed hash-identical.
Profile-A expanded raw paths are historical; complete actual observations and
the original database/controller remain in its pushed replay archives. Two
reusable RT build roots remain, each below3GiB. Current B inputs/raw stay until
this evidence is pushed. No whole-image compiler/admission batch ran.


## Blocking events fix overlap; ten-block confidence criterion still fails

Commit60862e36d preserves the polling profile. The controller now uses dedicated
command/start/report pipes for each client. Native blocking reads replace all
start/completion polling sleeps. Selection, CPU assignment and readiness replies
finish before the parent starts its existing pair clock. Timed pair completion
still includes native pipe wakeups and completion reporting, identically in all
cells. No kernel or compiled policy changes. [Controller](applications.cpp).

A fresh full-size functional boot uses8 scan and100 lookup requests per cell,
matching cost work rather than the earlier short2-request check. All five pairs
overlap. All42 compatibility observations pass,20 routing rows contain exactly
432 selected compiled mmap calls and zero wrong-version calls, and both graphs
retire. The two clients remain different process groups over one read-only inode.
[Functional intervals](data/profile-event-functional-pairs.csv),
[jobs](data/profile-event-functional-applications.csv),
[compatibility](data/profile-event-compatibility.csv),
[routing](data/profile-event-routing.csv), [leases](data/profile-event-graph-retirement.csv).

The same event-controller binary runs a separate native boot and two independent
probe-free compiled boots,10 blocks each, with the frozen B database, work counts,
cell rotation and per-block CPU assignment. All220 cost jobs/110 pairs pass exact
query values, checksums, CPU, selection, overlap and immutable-file checks.
The separate native boot has median40.400ms. Within compiled boots:

| Assignment | Replica1 | Replica2 |
|---|---:|---:|
| Native global |43.682ms|39.890ms|
| Unchanged compiled global |42.532ms|39.690ms|
| Eager global |226.118ms|198.631ms|
| Eager scan / unchanged lookup |39.373ms|36.818ms|
| Unchanged scan / eager lookup |214.681ms|199.969ms|

Mixed medians beat each measured fixed global choice in both boots. However,
**usefulness remains unaccepted for this ten-block run**: the predeclared20,000
paired-block bootstrap95% interval has upper ratios1.00423 against native and
1.02431 against unchanged in replica1. Replica2 passes all three comparisons.
No sample is dropped: replica1 native pairs range41.06–464.96ms, unchanged
39.86–226.66ms, and mixed37.90–50.44ms. Replica2 also retains a348.83ms mixed
pair. These elapsed observations do not by themselves attribute the stalls to
host or guest activity. A promising median is not the declared confidence result.
[All jobs](data/profile-event-applications.csv), [pairs](data/profile-event-pairs.csv),
[medians](data/profile-event-summary.csv), [contrasts](data/profile-event-contrasts.csv),
[per-client summaries](data/profile-event-app-summary.csv).

Median measured start/completion waits fall from milliseconds to90.4/129.6µs
in replica1 and85.6/121.5µs in replica2. This verifies the intended harness fix;
it does not turn a failed interval into an accepted benefit.
[Event waits](data/profile-event-event-overhead.csv).

Both compiled roots and field declarations remain byte-identical to profiles A/B.
Six actual program loads pass the existing kernel verifier, and all six graph
instances retire. No verifier, JIT, budget, KOperation or framework hot-path
instruction changes. Existing task-view dispatch overhead remains; no new per-call
latency study or zero-overhead claim. [Objects](data/profile-event-objects.csv),
[admissions](data/profile-event-admission.csv), [images](data/profile-event-images.csv).
The same representation/locks/lifetimes/callback/in-flight limitations above apply;
PoCs5/6 remain unaccepted and linked-name gain is0.

Raw:results/rt-policy-conflict-20261017-01/kvm/{native-event,compiled-event-1,
compiled-event-2,functional-event}/. [Exact frozen replay archives](data/profile-event-archives.csv)
retain every sample, library, database, controller, source dependency and recipe.
After60862e36d was pushed,225 completed B raw/source/binary duplicates were removed,
6,270,976 allocated bytes; all three B archives retain identical hashes and pass
CRC readback. [Cleanup inventory](data/profile-B-raw-retirement.csv).
Two reusable RT build roots remain. No whole-image batch ran.

The next confirmation is declared before fresh measurements:32 blocks in each of
two independent compiled boots, a fresh32-block separate native baseline, the same
binary/database/policies/work counts/cells, and the same20,000 paired-block
bootstrap criterion. All ten-block results remain a failed pilot; confirmation
uses only its newly collected samples and retains every observation.


## Fresh 32-block confirmation passes the declared catalogue

The confirmation was declared in7f911d6a4 before any new cost observation. It uses
32 blocks per compiled boot,two independent boots,and a fresh32-block separate
native baseline. Only the sample count changes from the failed event pilot:
the controller binary,database,library,policies,work counts,rotation,CPU schedule,
parent-wall primary metric and20,000 paired-block bootstrap rule remain fixed.
All704 fresh cost jobs and352 pairs have exact query values/checksums,correct
CPU/selection,positive overlap and identical database hashes before/after each
boot. All samples,including stalls,remain in the extract. Pilot samples are
excluded from this confirmation. [Jobs](data/profile-confirm-applications.csv),
[pairs](data/profile-confirm-pairs.csv), [process groups](data/profile-confirm-groups.csv),
[native warm-up](data/profile-confirm-warmup.csv), [event waits](data/profile-confirm-event-overhead.csv).

| Assignment | Confirmation1 | Confirmation2 |
|---|---:|---:|
| Original native global |38.999ms|40.562ms|
| Unchanged compiled global |38.573ms|40.065ms|
| Eager global |196.471ms|194.972ms|
| Eager scan / unchanged lookup |36.419ms|37.522ms|
| Unchanged scan / eager lookup |192.915ms|197.209ms|

Mixed policies reduce pair completion by5.58% and6.35% against the best measured
global choice,unchanged compiled. The paired-bootstrap95% intervals for the
mixed/global ratios are[0.93143,0.95833] and[0.92083,0.95177]. Against the original
native global arms,the improvements are6.62%/7.49%,with intervals
[0.92013,0.95236] and[0.90960,0.94143]. Both eager-global comparisons also pass.
Thus all six predeclared comparisons pass in the fresh data.
[Exact medians](data/profile-confirm-summary.csv), [confidence intervals](data/profile-confirm-contrasts.csv).

The independent native-only boot has median40.970ms;the mixed medians are11.11%
and8.42% lower numerically. Those cross-boot percentages are secondary readbacks,
not paired estimates. All boots use the same L1-enabled Linux7.1.8 execution
image. The separate native-only boot loads no component views and executes the
original native mmap implementation. This is not a separately built stock-kernel
comparison. Same-image native arms isolate the assignment comparison from image
changes. [Actual image hashes/versions](data/profile-confirm-images.csv).

The client preferences are conditional on their co-runner's policy. Holding the
lookup client unchanged,the scan finishes36.239/37.311ms with eager mapping
versus38.345/39.856ms unchanged. Holding the scan eager,the lookup finishes
7.543/7.814ms unchanged versus196.241/194.728ms eager. Its median minor-fault count
is297/299 unchanged versus102,700 eager;the original scan reads every row and
the indexed request touches only its selected row. This is a useful conflict for
the two measured clients,not a claim about all SQLite servers or every adaptive
global algorithm. The finite global catalogue is original native,unchanged
compiled and eager compiled;the reverse mixed assignment is a negative control.
[Client elapsed/fault summaries](data/profile-confirm-app-summary.csv).

The full-size functional evidence is reused from the already pushed
functional-event boot,not presented as a new boot: same exact controller binary,
roots,field declarations,image and8/100 requests. Its42 observations,432 exactly
selected compiled calls,zero wrong-version calls and5 overlapping pairs still
apply. The four newly loaded compiled graph instances in the confirmation also
pass admission and retire. Entries labelled functional-event in these extracts
are the prior two instances. [Compatibility](data/profile-confirm-compatibility.csv),
[routing](data/profile-confirm-routing.csv), [actual loads](data/profile-confirm-admission.csv),
[graph retirement](data/profile-confirm-graph-retirement.csv).

| Compatibility obligation | Checked boundary and observation | Remaining limit |
|---|---|---|
| Representation | Original signature/layout/fields;only bounded MAP_POPULATE addition;other arguments retained | No layout change or migration |
| Synchronization/lock order | Pure scalar policy has no memory/locks/atomics/calls;both use original Linux mapping/fault operations | Native Linux synchronization is relied on,not re-proved |
| Ownership/lifetimes | No added pointers/references;read-only same-inode aliases and live SQLite connections survive switches;graphs retire | No concurrent writer or new stateful allocator |
| Callbacks | Policy has no calls/addresses/escaping values | Worker/IRQ version selection not covered |
| In-flight calls | Task self-selection at the native bpf boundary between synchronous mmap calls;existing graph leases | Not an arbitrary whole-kernel drain proof |
| Migration/rollback | Unchanged representation;invalid selector returns EBADF;live mapping survives selection and restore | Restoring code does not undo population/residency effects |

These are explicit obligations for composition with one existing legal Linux
mmap flag. The compiler checks the pure bounded interface,and the existing kernel
verifies every actual program. This does not establish compatibility of two new
stateful algorithms. It does not accept the larger aliased-effect rollback PoC5
or shared-state PoC6. No kernel/verifier/JIT/budget/KOperation change is made.
The existing task-table load/indirect dispatch remains on the call path;no new
framework hot instruction is added and zero total overhead is not established.
These are application timings;no new per-call latency distribution is claimed.

The demonstration headline gains one bounded memory-component usefulness case:
two process groups,two versions of one already-linked function. Linked-name
gain is0. The current named union is read back with source commit/time in
[headline scopes](data/profile-confirm-linked-headline.csv);it is not one jointly
resident cohort,and other workstreams' names are not credited to this step. Scheduler
algorithm conflict and the broader compatibility goals remain open.

Raw:results/rt-policy-conflict-20261017-01/kvm/{native-confirm,compiled-confirm-1,
compiled-confirm-2}/. [Frozen confirmation replay archives](data/profile-confirm-archives.csv)
retain exact inputs,compiler IR,controller/source/library/database,plans,recipes,
and complete outputs. Referenced functional raw remains in profile-event-outputs.zip.
After7f911d6a4 pushed,144 completed event raw duplicates were removed,688,128
allocated bytes;both CRC-checked event archives remain hash-identical.
[Cleanup inventory](data/profile-event-raw-retirement.csv).
Two reusable RT build roots remain;no whole-image compiler/admission batch ran.


After2c2db3ae2 was pushed,the completed confirmation raw directories,command/
serial/tar duplicates and the entire policy-conflict build subtree were removed:
154 files,73,416,704 allocated bytes. All17 retained replay-archive/base-input/
execution-image paths remain hash-identical;all eleven ZIPs pass CRC readback.
[Final retirement inventory](data/profile-confirm-raw-retirement.csv).
Expanded raw and temporary build paths above are historical;the frozen replay
archives retain their exact inputs and outputs. No active reader was removed.
The two reusable RT roots remain below3GiB each.
