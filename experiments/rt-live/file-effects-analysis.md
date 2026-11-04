# Per-process file effects with resumable rollback

Two co-running process groups now use **13-export views**, up from12. The new
export is the already-linked `__x64_sys_dup3`; each distinct O0/O2 ten-export
base shares the resident munmap, mseal and dup3 graphs. There are23 loaded graphs
and26 initial bindings. This step adds no global linked name: RT's last joint
common-image readback remains2,518, scheduler272/canonical BusyBox149. No
whole-image guest or admission batch ran. [Initial and trial bindings](../../archive/experiments/rt-live/file-effects-data/compiled-bindings.csv),
[unchanged preceding objects/authority](../../archive/experiments/rt-live/file-effects-data/unchanged-inputs.csv).

The [controller](file_effects_demo.cpp) applies the existing generic
[verified sparse merge](task_views.bpf.c),
[owner](task_view_trial.h) and [effect trial](task_view_effects.h) to a real
aliased Linux object graph. The helpers, kernel, compiler, verifier and
KOperations are unchanged. Apply/undo are explicitly supplied native bootstrap
callbacks, with caller-provided progress records and affected-user quiescence;
they are not automatically inferred or a fully compiled runtime ledger.

## Actual KVM and native comparison

Separate native, observed compiled and probe-free compiled four-CPU KVM boots
all return0/errors0. Both compiled arms have3,562 passing child checks plus55
parent graph checks. Of these,3,551 child observations and all55 graph
observations equal the separate native arm. Seven common controller controls
use native placeholder acknowledgments or expected refusal codes rather than
native view operations; four additional compiled-only checks exercise owner
initialization/base selection. These11 controls receive no native-equivalence
credit. [Arms](../../archive/experiments/rt-live/file-effects-data/arms.csv),
[differential accounting](../../archive/experiments/rt-live/file-effects-data/differential.csv),
[all observed checks](../../archive/experiments/rt-live/file-effects-data/compiled-functional.csv).

The native oracle boots the same retained L1-enabled Linux7.1.8#6 image separately
and loads no target programs. It is not a separately built stock kernel. All
three arms retain TSC. Six final BusyBox subprocesses each complete eight
file-copy/compare/remove iterations and reap before the retirement checkpoints.
An earlier native/compiled four-effect control also passed; its exact closure
and outputs remain separate and give no final five-effect credit.
[BusyBox](../../archive/experiments/rt-live/file-effects-data/busybox.csv),
[earlier controls](../../archive/experiments/rt-live/file-effects-data/four-effect-controls.csv).

Two CLONE_FILES process groups have separate address spaces but share the real
file table, two retained memfd open-file descriptions, descriptor aliases and
file-backed pages. During64 rounds per group, compiled dup3 changes each target
slot to the same backing file, preserving the requested FD_CLOEXEC state. Two
mappings per group check both groups' bytes on four pages. Explicit acquire/
release workload barriers serialize cursor writes and prevent a later byte
write overtaking the peer's read. The peer observes the shared open-file offset
through its own alias. These workload barriers are not framework hot-path work.

The observed arm records **133 compiled dup3,260 mmap,257 munmap, two pause and18
getuid calls** at real syscall entries:670 calls/five unique exports. Eight other
bound exports have no execution credit in this workload; this includes mseal,
whose separate previous execution evidence remains in the
[memory-view step](memory-shared-analysis.md). No BPF test entry supplies these
counts. [Per-function counts and empty timing cells](../../archive/experiments/rt-live/file-effects-data/per-call.csv).

## A committed peer and a partial inverse

Both groups initially sleep inside compiled pause frames. After those calls
return, each self-selects a complete thirteen-export view at the existing native
bpf-syscall boundary. Parent source descriptors then close. Group0 retains an
ordinary private descriptor for the peer's old view before the peer releases
it; this is cold reference ownership, not a program-ID lifetime inference.

With group0 gated outside affected operations, group1 switches from generation
1301 to1300 and commits five real effects: descriptor rebinding, a new shared
mapping, a page-cache byte change, a shared file-offset change, and a permission
change on its own existing VMA. Its new read-only alias retains the shared byte.
The initial offset64 becomes4160, byte1 becomes225, target1 aliases the backing
inode with FD_CLOEXEC cleared, and its original mapping becomes read-only.

Group0 then switches1300→1301 while the peer remains gated. Its snapshot starts
from that committed state. The same five effects change its own target slot,
create another mapping, change byte0 to224, advance the offset to8256 and change
its own VMA permissions. Apply deliberately returns EIO **after** those effects;
the ledger refuses commit with EOWNERDEAD. The first inverse restores its VMA
permissions and the offset4160 and removes its new alias, then deliberately
returns EAGAIN with byte0 and target0 still changed. Commit remains refused.
The active journal and both version graphs stay live. This is a returned fault
injection at a known boundary, not asynchronous process failure.

The parent checks actual inode aliases, descriptor flags, shared offset,
parent-visible page bytes and `/proc/<pid>/maps` permissions at each stage.
When released, the same inverse resumes its remaining prefix: it restores byte0
and target0's retained original file/flags, without replaying the completed
unmap, permission or offset actions. The helper then restores generation1300.
The peer's committed byte225, offset4160, target1 binding/flags and read-only VMA
remain intact. Native runs the same real apply/undo operations directly.
[Five parent checkpoints](../../archive/experiments/rt-live/file-effects-data/compiled-graph.csv),
[view generations](../../archive/experiments/rt-live/file-effects-data/compiled-versions.csv).

Each trial really executes mmap from the opposite base version, once per group,
while its effects run. The counters join the actual worker PID to that other
loaded graph, supplementing owner fdinfo. [Trial-entry witnesses](../../archive/experiments/rt-live/file-effects-data/trial-entry-calls.csv).
Mprotect, pwrite and lseek remain native workload/oracle operations below this
component; no compiled coverage is claimed for them.

## Ownership, compatibility and remaining work

The probe-free arm never attaches observers. With both parent view producers
closed, all23 target graphs remain live during the partial inverse, owned by
tasks/private trial descriptors. After rollback, the unselected ten-graph
version retires and thirteen shared/current graphs remain. Restoring the first
task leaves those thirteen for the peer; restoring the second retires all23
while both tasks are still alive. Only ENOENT counts as retirement. There are69
post-observer-detach graph checks in the observed arm and92 checks in the
probe-free arm,161 total. [Probe-free lifetimes](../../archive/experiments/rt-live/file-effects-data/leases-lifetime-counts.csv),
[all graph observations](../../archive/experiments/rt-live/file-effects-data/leases-leases.csv).

Code restoration preserves the peer's committed effects. Its retained new alias
still reads225 after native selection; mappings release during normal task
cleanup. The rolled-back temporary alias was already removed by the inverse.
Source descriptors, private backups, mappings and tasks have explicit owners;
no callback/worker/IRQ is introduced. The
[compatibility obligations](../../archive/experiments/rt-live/file-effects-data/compatibility.csv) distinguish
representation, synchronization/lock order, ownership/lifetimes, callbacks,
in-flight calls, migration and rollback.

This is a bounded composition on unchanged layouts with the same-source O0/O2
versions and native Linux's memory/file algorithms behind checked calls. The
caller quiesces affected users during apply/undo and supplies the inverse.
It does not prove arbitrary concurrent inverses, different stateful algorithms,
automatic effect discovery, worker/IRQ ownership, process-death recovery or
layout migration. General PoCs5/6 remain unaccepted and their earlier closed
six-hour timebox is unchanged. The per-process headline moves12→13; the global
headline gains zero. Existing conflicting-policy usefulness gains retain their
separate [SQLite scope](policy-conflict/analysis.md).

## Static code and replay

No timing study ran; per-call medians/tails remain unmeasured. This cold
composition adds no per-call operations, but the existing task-table load and
indirect dispatch remain. The actual dup3 JIT export is44 instructions/168bytes;
native is9/28 through return, plus four alignment int3 bytes. The35 additional
static instructions are four entry/frame instructions, three null/trap
instructions,26 net instructions in the three guarded pt_regs-load sequences,
one return conversion and leave. No removal or measured cost for these checks
is claimed. [Decoded instructions](../../archive/experiments/rt-live/file-effects-data/instructions.csv),
[body versus allocation sizes](../../archive/experiments/rt-live/file-effects-data/code-counts.csv).
Each complete manager still processes348,700 instructions under the unchanged
1,000,000 limit. [Admission work](../../archive/experiments/rt-live/file-effects-data/verifier-work.csv).

Raw: `results/rt-file-effects-20261018-01/`, including all five KVM boots,
commands, source/loader closure, exact graph objects/authority/IR, image
references, static dumps and collection recipes. Frozen final inputs/outputs
and the earlier four-effect binary/source are archived before duplicate
retirement. All22 preceding target objects remain byte-identical. Dup3's
canonical Batch05 IR is rebound with the existing image/field linker: one
descriptor changes, zero GEPs, and ordinary llc emits the object admitted here.
There is no bytecode patch. The pinned exact execution/source images remain
under the preceding task-sleeping/cpu-arrivals result directories.

## Pushed evidence and retired duplicates

After `081a8de74` reached origin/main, retired514 owned expanded
build/raw files (13,217,792 allocated bytes). All three replay
ZIPs pass CRC and all10 retained canonical/archive/image files remain exact.
The expanded KVM/code paths above are historical; their complete contents are
in outputs.zip. Two RT build roots remain. Inventory, deletion plan and receipt
are retained under the raw run's `cleanup/`.
[Removed roots](../../archive/experiments/rt-live/file-effects-data/cleanup.csv),
[Retained artifacts](../../archive/experiments/rt-live/file-effects-data/retained.csv).
