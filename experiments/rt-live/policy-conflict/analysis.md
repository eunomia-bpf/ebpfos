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
[routing](data/profile-A-routing.csv), [retirement](data/profile-A-retirement.csv).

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
