# Per-process file resize with live shared mappings

The file/memory views grow **15→16 bound exports per group** and **seven→eight
witnessed exports**. The already-linked `__x64_sys_ftruncate` runs eight times at
its real syscall entry, four per process group. Both immutable views coexist:
group0 uses the previously accepted eager mapping policy, group1 demand mapping.
They share six added graphs, including the unchanged resize implementation;
there are26 loaded graphs and32 bindings. The remaining eight exports are
unobserved. Legacy priority-query controls remain bound but unexecuted; this is
not a scheduler-policy demonstration. No unique globally linked name is added.
[Bindings](../../archive/experiments/rt-live/file-resize-data/compiled-bindings.csv),
[actual resize calls](../../archive/experiments/rt-live/file-resize-data/truncate-entry-calls.csv),
[all per-function observations](../../archive/experiments/rt-live/file-resize-data/per-call.csv).

Three separate KVM boots—native, observed compiled, and probe-free compiled—each
pass3,879 child checks, six descriptor-table checks, and six task-policy checks.
Each compiled boot matches3,875 native child observations; four view-selection
controls receive no native-equivalence credit. Both groups also complete their
unchanged eight-round BusyBox copy/compare/remove job. Actual compiled counters
record941 calls over eight distinct exports, including260 mmap and256 munmap
calls. All boots use4 CPUs/2GiB and TSC before/after, on the same derived
L1-enabled Linux7.1.8#6 image; native loads no target graphs. This is a separate
native boot, not a separately built upstream-stock kernel.
[Arms](../../archive/experiments/rt-live/file-resize-data/arms.csv),
[differentials](../../archive/experiments/rt-live/file-resize-data/differential.csv),
[BusyBox](../../archive/experiments/rt-live/file-resize-data/busybox.csv),
[images](../../archive/experiments/rt-live/file-resize-data/images.csv),
[versions and registration](../../archive/experiments/rt-live/file-resize-data/kernel-versions.csv).

## One inode, two address spaces and distinct task views

Both groups retain two mappings of the same memfd inode/page cache and one
shared open-file description. Their descriptor tables have already split;
their private target descriptors retain different inode identities and flags.
After64 rounds of checked peer writes, barriers quiesce mapping accesses for
resize. Group0 truncates four pages to two through its selected compiled entry.
Both groups check the shorter inode, unchanged prefix bytes, and unchanged
shared file offset64. Each forks a child whose access to the truncated tail
actually terminates with SIGBUS; both children are reaped before regrowth.

Group1 regrows the same inode through its own selected entry. Both old mappings
in each address space see zero-filled tail pages without remapping. Invalid fd,
negative length and read-only descriptor calls retain native refusals. The
file offset remains64 throughout. Code rollback then preserves the completed
file effects: group0 sees the zero tail after restoring native bindings. Only
its explicit native pwrite inverse restores the saved tail bytes. Both groups
check the complete snapshot through both aliases, with the offset still64.
This is caller-supplied restoration of a quiesced file extent, not automatic
state/effect inference or a kernel data-layout migration.
[All162 named file-effect checks](../../archive/experiments/rt-live/file-resize-data/shared-file-effects.csv),
[compatibility obligations and limits](../../archive/experiments/rt-live/file-resize-data/compatibility.csv).

Linux's original resize/mapping locking, lifetime and permission checks remain.
These are two mapping policies over one native allocator and a shared original
resize body. The finite alias/interleaving result does not establish two
replacement stateful allocators, arbitrary concurrent writers, worker/IRQ
propagation, or a general invariant proof. General PoCs5/6 remain unaccepted;
their earlier closed timebox is unchanged. The previous SQLite usefulness
result keeps its own declared-catalogue scope; no new application speedup or
timing study is claimed here.

## Generic registration and observer lifetime

The retained task-view image lacked the new source body's `ksys_ftruncate`
registration. The existing BTF/live-text selector generates its original
prototype declaration. A generic cold registration-delta unit registers only
syscall components, preserves the selector's KF_DESTRUCTIVE, and adds
KF_SLEEPABLE. Actual linked flags are96, with one resolved FUNC ID63039. No
original function body or task selector changes; the old aggregate native
object is retained and the cold object appended. Existing callable checks and
source writer permissions remain. The new body is relocated from P's actual
image and admitted by the existing verifier, without a new KOperation or
budget/semantic change. This is incremental image assembly, not a whole-image
compiler/admission batch. P's scratch retired during intake; the original
component IR was recovered from its committed replay archive.
[Resolved set](../../archive/experiments/rt-live/file-resize-data/resolved-native-delta.csv),
[cold source](../../tools/componentizer/native_set/sleepable_registration_delta.c).

Four actual final load controls pass: ordinary syscall programs refuse−13;
non-sleepable components and non-syscall components refuse−22; the authorized
sleepable component executes the original call and returns EBADF. The first
control incorrectly expected its nominal non-sleepable case to reject, because
libbpf's syscall section handler adds BPF_F_SLEEPABLE. Its failed expectation
is retained. The final preparation callback records and applies the actual
flags at the load boundary; it changes no verifier answer.
[Final controls](../../archive/experiments/rt-live/file-resize-data/native-delta-controls.csv),
[initial expectation](../../archive/experiments/rt-live/file-resize-data/initial-control-expectation.csv).

An initial observed boot passed the file-state checks but failed one retirement
check: a fixture loop detached only versions0..6, retaining the new version7
observer. The common loader now provides `detach_observers()` over every loaded
record and its destructor uses it too. The final controller uses this generic
operation. In both final compiled boots, all producer descriptors and observers
close before task-only lifetime checks; actual ID counts are **26→16→0**, with
156 total passing graph observations. Only ENOENT is retirement credit. The
probe-free boot creates no observers. The initial failing boot receives no
accepted lifetime credit.
[Initial failure](../../archive/experiments/rt-live/file-resize-data/initial-observer-failure.csv),
[observed lifetime](../../archive/experiments/rt-live/file-resize-data/compiled-lifetime-counts.csv),
[probe-free lifetime](../../archive/experiments/rt-live/file-resize-data/leases-lifetime-counts.csv).

Static resize-root disassembly is35 instructions/127 bytes versus native
nine/28. The26 extras are four entry/frame, three NULL-contract, seventeen net
argument-read/guard, one return-conversion and one frame-release instructions.
Both bodies call the same native ksys_ftruncate address. No required check is
removed. The registration filter and observer cleanup run cold; they add no
ordinary-call operation. Existing task-table selection and JIT guards/frame
cost remain. Per-call median/tail are unmeasured; no zero-total-overhead claim.
[Instructions](../../archive/experiments/rt-live/file-resize-data/instructions.csv),
[counts](../../archive/experiments/rt-live/file-resize-data/code-counts.csv).

Raw: `results/rt-truncate-20261018-01/`. CRC-checked base and final input/output archives
retain exact executed sources, headers, original aggregate object, both source
images, original/relocated component IR, policies, selected objects, SDK inputs,
controllers, all three final boots and initial diagnostics. The derived
executable image and accepted resize triple remain reusable. Expanded scratch
and guest copies retire only after this analysis and CSVs are pushed.
[Archives](../../archive/experiments/rt-live/file-resize-data/archives.csv).

Source review additionally scopes the registration filter to its own resolved
ID set, so it cannot impose its component restriction on unrelated kfuncs.
The final image and all three primary boots plus four load controls were rebuilt
and rerun after that correction; results above refer to those final runs. The
preceding passing cohorts remain separate diagnostics. The base replay is
inputs.zip; final-inputs.zip supplies the final source/object overlay, and
final-outputs.zip contains all final observations. No accepted observation is
inferred merely from the initial passing image.

Current canonical whole-image named union is3037;this component contributes
zero new names and a real resize-entry witness. This union is not one joint
active kernel;the largest retained common RT cohort remains2,518.
[Headline readback](../../archive/experiments/rt-live/file-resize-data/headline.csv).

After execution commit e4657aea2 reached origin/main,cleanup removed1,158 owned
expanded build/raw files,1,241,325,568 allocated bytes. All nine retained paths
(four replay archives,two executable images,three canonical component files)
remain SHA-identical,and all four ZIPs pass CRC. The inventory and kept hashes
were persisted before deletion. No foreign/canonical input was removed;exactly
two reusable RT build roots remain.
[Cleanup](../../archive/experiments/rt-live/file-resize-data/cleanup.csv),
[retained inputs](../../archive/experiments/rt-live/file-resize-data/retained.csv).
