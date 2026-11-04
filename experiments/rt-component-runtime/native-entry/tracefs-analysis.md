# Tracefs callback joins seven BusyBox components

Sixteen original Linux entries now execute in seven independently published
groups. The new entry is `tracefs_d_revalidate`, reached through Linux's actual
directory operations table. Separate native and compiled KVM guests pass
**422 current checks**, including eight held-call switches, 32 path/file cases
and exact callback result/count histories. A fresh preceding six-component
pair passes **352 checks**. [Check scopes](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-data/checks-summary.csv)
separate these fresh comparisons from historical tables retained by the earlier
extractors. This adds one actual replaced path function: sixteen of 1,012,
about **1.58%**; the 80% goal remains distant.

## Selection, source and linking

WK's completed open-boundary `20261014T200028Z` admits this original body and
closure. Its [selected row](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-data/wk-selection.csv) has a retained
four-argument native BTF entry, no external source callee, and no source write
or registration. It is a real operations-table callback over live dentry and
eventfs state. Ordinary tracefs files take the NULL private-data branch; event
directories and files read the original eventfs `is_freed` bit. Those properties
make it suitable for extending actual runtime coverage with the existing
checked read-only source interface.

The runner selects the unmodified original from the matching image's
`/var/tmp/sc-native-inline-cr4-20261012/image/fs/tracefs/inode.o`, read in place.
Version two applies ordinary O3 to the same body. The existing C++ source/BTF
tools retain the actual inode, name, dentry and flags interface. The established
pipeline lowers read-only address values to independently checked reader
subprograms; it preserves the source's NULL branch and bit test. No guard,
clamp, private object, native fallback or new compiler rule replaces the source
operation. Both [field tables](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-data/source-writes.csv) are empty because
the callback writes no kernel fields.

Each version has its own component object, with source and reader members
linked as subprograms. Loading binds the actual entry symbol and BTF FUNC
**61817**, prototype **24379**. There is no source native import and no new
native-set registration. The ordinary callback reads no publication journal
or symbol table. The six preceding source modules and twelve authority tables
remain [byte-identical](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-data/source-regression.csv).

The existing product C tracing-set runtime instantiates a seventh registration
journal. Preparation, binding, synchronous update and inverse operations run
inside the verified compiled manager. C++ transports requests and observes
results; Python selects inputs, runs tools/guests and extracts reports. L1
receives no new policy. The [program records](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-data/tracefs-programs.csv)
have **302/304 BPF slots**, six functions and **1,672/1,682 JIT bytes**. Versions
process **5,510/5,521** instructions, the manager **3,088**, and the separate
native observer **76**, all under the unchanged **1,000,000** limit.

## Actual calls and quiescent switching

The guest mounts tracefs on its private `/tmp/rt-trace` and opens `tracing_on`
before publication. That descriptor remains open across all eight updates.
Children are forked before threads, wait behind pipes and perform a real
tracefs lookup on CPU 1. The publisher runs on CPU 0 and the parent observer
on CPU 2. The first callback for each child holds until the observer sees both
the group and actual binding UPDATING; only then does the parent release it.

The diagnostic uses blocked SIGRTMAX for this seventh group. Earlier groups
already use 24 distinct real-time signals; allocating eight more would exceed
the available range. The new bit starts clear, is observed by the held call,
and is consumed with `sigwaitinfo` after publication returns, before the next
child starts. This is diagnostic coordination, not an ordinary-call runtime
protocol. All eight [gate records](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-data/tracefs-gates.csv) observe bit
63 explicitly before their loop expires, with no bad count. No diagnostic cap
truncates the original operation.

All eight [whole-call histories](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-data/tracefs-trials.csv) retain the
old version before and after the source callback. Epochs advance from one to
nine; each update preserves all six other registration journals. The earlier
groups retain their 48 held switches and sixteen partial-publication reversals.
This finite compatible-code test does not establish arbitrary saved frames,
all possible callers or a general concurrent graph-switch proof.

Both new versions execute real BusyBox tracefs calls. After the synchronous
inverse, [compiled counters](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-data/tracefs-counts.csv) conserve **1,285**
entered/completed calls, including **1,149** labeled BusyBox calls and all eight
held calls. Removal reaches ABSENT at epoch ten, preserves six other journals
and leaves both retired counters stopped during a later BusyBox workload. The
compiled policy then closes their program descriptors. This tests the recorded
entry inverse; the source callback itself performs no registrations. Descriptor
close supplies no physical code-reclamation claim.

## Separate-native differential and live objects

The workload repeatedly reads `tracing_on`, checks the events/sched directories
and resolves `events/sched/sched_switch/enable`. All nine BusyBox outputs match
native Linux run separately, including the removed phase. In each epoch four
additional [path cases](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-data/tracefs-cases.csv) check:

- exact directory/regular-file results for the four paths;
- ENOENT for a missing child of a directory and ENOTDIR below a regular file;
- the retained descriptor's device/inode identity against its own pre-switch
  identity, plus a rewind/read of its unchanged `tracing_on` value.

All 32 cases agree across guests. Device/inode numbers are compared within
each guest, not equated across independent filesystems. The held descriptor
keeps the same real Linux object; no source object is copied or migrated.

The [eight callback prefixes](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-data/callback-prefixes.csv) also match
exactly: entered, completed, zero/nonzero results and BusyBox call counts in
the native single observer equal the sums of the two compiled versions after
every active epoch. The final active prefix has **1,285 nonzero results** in
both guests, with zero false returns. This catches lost/duplicated callback
execution in this schedule, beyond merely matching command output. The raw
native schema exposes one observer through two version columns; the
[unique native stream](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-data/native-observer-counts.csv) uses one column
as version zero and does not sum those duplicate views.

[Context counts](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-data/tracefs-kinds.csv) show both private-data branches
in both compiled versions: **140 ordinary / 504 event** calls in version one
and **140 ordinary / 501 event** in version two. The native observer sees
**312 ordinary / 1,117 event**, including the later removed phase. The test
uses live eventfs objects whose freed bit is clear. It does not exercise a
concurrent eventfs deletion returning false, prove general RCU lifetimes or
establish all external aliases of eventfs types. Source locking and lifetime
discipline remain those of Linux's actual callers.

The preceding signal, address-fault, mapping, file, exec, allocator and wait
differentials also pass. The fresh preceding run
`results/rt-tracefs-sigabi-regression-20261014-01/` excludes the seventh journal
and passes all 352 checks; its manager processes 2,967 instructions. The first
build and both guests of the new step pass. No counterexample or new rule is
hidden behind the source selection.

## Timing, identity and remaining obligations

[Measured switching](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-data/timings.csv) has median **529.429 ms** over
eight updates; removal takes **321.254 ms**. These include management transport,
the deliberate held call and L1 grace periods. Instrumented batches of four
path/file cases have median **41.401 us native** and **79.235 us compiled**.
Each batch includes path lookups, negative lookups and retained-descriptor
operations. This observed higher compiled time is not an isolated source-call
cost; diagnostic counters and the checked source-reader calls remain in the
measured path. No zero-total-overhead or near-native performance claim follows.

Both pairs use separate native and compiled four-vCPU, 1,024-MiB guests with
`qemu-system-x86_64 -enable-kvm -cpu host`. The actual image SHA-256 is
`a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`.
This retained L1 Linux 7.1.8 image, from generic kernel pin
`afcb9745d94aecc2c106f8908342d2ff27172d3b`, uses LLVM/LLD 18.1.3 and the previously
recorded typed-store/global-contract extensions and entry replacement substrate.
It is **not unmodified stock Linux or the latest WK checker image**.
[Execution identities](../../../archive/experiments/rt-component-runtime/native-entry/tracefs-data/execution.csv), actual compiler/runtime
bundle records and compressed outputs remain under
`results/rt-busybox-tracefs-20261014-01/` and the fresh regression root above.

No kernel, compiler rule, native-set registration, verifier condition, budget or
KOperation changes. No whole-image batch or new RT build tree is created.
The existing active L1 input is reused in place. Source layouts stay unchanged;
complete source effect discovery, all live caller/alias closure, joint all-user
layout migration and rollback, arbitrary saved frames and physical reclamation
remain open. This step supplies no live-layout migration claim.
