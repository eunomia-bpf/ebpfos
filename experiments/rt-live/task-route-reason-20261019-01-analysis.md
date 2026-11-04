# Task routing refusals distinguish absent native functions

Raw: `results/rt-task-route-reason-20261019-01/`. The shared named service now
reports **task_entry_unavailable** for ENOENT returned by cold task-view
preparation after it has already found the native BTF FUNC. A function absent
from native BTF still reports **missing_native_entry** at native_entry. Kernel
errno,admission,prototype,context and publication checks are unchanged.
[Actual classes](../../archive/experiments/rt-live/task-route-reason-20261019-01-data/refusal-details.csv),
[before/after](../../archive/experiments/rt-live/task-route-reason-20261019-01-data/class-change.csv).

The preceding real vm_munmap refusal exposed this distinction:its ELF body and
BTF function exist,but this task-view substrate binds actual syscall-table
entries. It cannot route that internal function per task. ENOENT from this
phase is not sufficient evidence of a missing body or inlining,so this result
adds **zero covered-through-linked-caller names**. Global function-link refusal
classification is untouched. This is a generic phase/scope classification;
there is no function-name branch,caller exception or weakened loader rule.

Two new KVM boots use the same native image and prepared component objects as
the [writable component step](memory-helper-20261019-01-analysis.md). The common
controller is rebuilt from a pinned current product source snapshot plus the
one reporting patch. The original cached controller's receipt supplies the
before classification;this is not a matched rebuild of all its old sources.
Both actual controller hashes,the new source parent and changed header are
retained. No source-admission or whole-image batch is rerun.
[Identities](../../archive/experiments/rt-live/task-route-reason-20261019-01-data/identities.csv),
[source snapshot](../../archive/experiments/rt-live/task-route-reason-20261019-01-data/source.csv).

The named session first selects the original and eager two-export catalogues,
runs the complete shared-inode workload,and rolls back twice. It then requests
an actually absent function,and a three-export catalogue containing vm_munmap.
Both require_all requests return ECANCELED with per-function ENOENT details;
active/history remain empty. The three-export request does not partially
publish its otherwise valid mmap/munmap members. Final status remains native.
[Complete protocol](../../archive/experiments/rt-live/task-route-reason-20261019-01-data/live/named-commands.csv).

The workload still executes **302 compiled calls:194 mmap and108 munmap**,
including131 calls in three packaged SQLite CLI processes. Two co-running
process groups retain different memory policies across live held/pending
writers,writer death and hot-journal recovery. Separate native/compiled boots
pass254 worker,60 VMA,8 journal and8 lock checks. The C bootstrap resource
journal reverses24 mappings/12 fds and recovers both real ENOMEM inverse
refusals. These are bounded state checks with the original native VMA writer;
full PoCs5/6 and arbitrary-function per-task routing remain unaccepted.
[Per-function calls](../../archive/experiments/rt-live/task-route-reason-20261019-01-data/function-calls.csv),
[scope](../../archive/experiments/rt-live/task-route-reason-20261019-01-data/scope.csv).

**New linked names0,lost links0 in this two-entry cut;per-call cost unmeasured.**
The reporting repair does not unlock vm_munmap or change the whole-image
headline. No new price,coverage or zero-overhead claim follows. Kernel/image,
verifier,JIT,budgets and KOperations are unchanged;the inherited2,048 versus
upstream256 subprogram cap remains. The shared code-call path is unchanged.

Run the retained plan through the same `python3 tools/rt.py run --plan PLAN
--work BUILD --out RUN --guest-jobs 2` interface. Extract with:

```sh
python3 experiments/rt-live/task-route-reason/analyze.py \
  --raw results/rt-task-route-reason-20261019-01 \
  --out archive/experiments/rt-live/task-route-reason-20261019-01-data
```

Landed reporting fix: `54ee5b215`. After push,retired2,200
completed own regular files/0 symlinks and57,141,984
logical bytes,not net freed space. All33 core CSVs reproduce exactly from the
CRC/member-SHA-checked outputs.zip before and after deletion,with zero new
compiler/KVM calls. inputs.zip retains matching image,candidates,controllers,
client,database,pinned source and plans. Restore executable modes and actual
symlinks for KVM replay;ordinary output-only ZIP extraction suffices for the
reader. Both RT roots remain below3GB. [Cleanup](../../archive/experiments/rt-live/task-route-reason-20261019-01-data/retirement.csv).
