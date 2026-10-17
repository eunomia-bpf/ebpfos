# Per-process database policies: first usefulness profile is negative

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
cohort and other lanes' additions are not attributed to this policy.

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
