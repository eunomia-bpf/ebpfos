# Two-export memory component under contended writes and failed inverses

Raw: `results/rt-memory-helper-20261019-01/`. The final separate native and
compiled KVM boots pass. Two co-running process groups retain original/eager
memory-policy versions, each containing both mmap and munmap syscall exports.
Both run at their real entries: **194 compiled mmap calls and108 compiled
munmap calls**,302 total. Three unchanged packaged SQLite CLI processes account
for131 calls,including14 munmaps. This extends the two-export component to the
writable shared-inode workload and its resource inverse failures;the earlier
inverse workload selected only mmap. **New whole-image linked names0**;the
frozen committed union is3,683. Per-call median/tail remain unmeasured.
[Per function](../../archive/experiments/rt-live/memory-helper-20261019-01-data/function-calls.csv),
[attribution](../../archive/experiments/rt-live/memory-helper-20261019-01-data/entry-attribution.csv),
[headline](../../archive/experiments/rt-live/memory-helper-20261019-01-data/headline.csv).

The common source,image and named-link/switch pipeline remains the entry point.
Both whole-version catalogues derive their member list with the existing shared
reader and use require_all. The workload's public planner adds
`--memory-unmap`:while SQLite writers hold or wait on native file locks,each
owner selects the other whole component and checks zero-length and unaligned
unmap rejection,and a real middle-page hole with both neighboring aliases
preserved. The shared crash reader now attributes every selected function to
every actual CLI child instead of assuming one function per child. It changes
no loader,verifier,selection journal or component-call code. No report change
allows an unobserved function to acquire execution credit.

The final pair passes **254 worker checks,60 unmap-state checks,8 journal
checks and8 lock-owner checks**. Each boot commits9 transactions,aborts8 and
kills one writer after actual dirty pages spill beneath a valid rollback-journal
header. A surviving differently-versioned CLI waits,recovers the hot journal
and commits;the replacement child inherits its group's version. Counters4/5/9,
zero payload,aliases and completed effects match native. Native and compiled
outputs and declared state tables compare equal. These are bounded workload
state checks,not an individual-call differential proof.
[Shared receipts](../../archive/experiments/rt-live/memory-helper-20261019-01-data/live/named-commands.csv),
[checks](../../archive/experiments/rt-live/memory-helper-20261019-01-data/checks.csv),
[unmaps](../../archive/experiments/rt-live/memory-helper-20261019-01-data/unmap-state.csv).

The existing C bootstrap resource journal reverses24 mappings and12 fd
duplicates in the compiled boot. Two real middle-unmap ENOMEM refusals now
occur while the munmap replacement is selected as part of that component.
The remaining alias/fd and both code leases remain live. Commit,new resource
creation and premature transport recovery refuse;after resource-limit repair,
retry preserves pre-existing neighboring aliases and a deliberately reused
address. Two separate failed code-restoration transports also recover without
repeating completed inverses. Final producer rollbacks restore native/history0.
The resource table contains240 rows:120 compiled and64 native exercised
checks,plus56 unexercised native view-only rows. The inverse table has68 rows:
34 compiled controls,26 exercised native controls and8 unexercised native
view-only rows,including four actual ENOMEM observations (two in each boot). These counts are not all independent invariants.
[Effects](../../archive/experiments/rt-live/memory-helper-20261019-01-data/effects.csv),
[inverses](../../archive/experiments/rt-live/memory-helper-20261019-01-data/inverse.csv),
[compatibility and limits](../../archive/experiments/rt-live/memory-helper-20261019-01-data/compatibility.csv).

The newer two-export image had been rebuilt from the older native base with
FILE_LOCKING disabled. Its preceding read-only workload did not detect that
configuration regression. The first writable native boot fails its initial
SQLite read with database-is-locked;the compiled exec also fails. Both receipts
remain and earn no successful workload credit. A private copy of the retained
native build changes exactly `CONFIG_FILE_LOCKING` from n to y and rebuilds
Linux normally. The existing image builder then adds the same committed L1
support and exact original native interfaces. Source compilation uses this
matching configured native build,and all candidate graphs are freshly rebuilt
for the new image. This is a boot-time configuration repair,not live layout
migration or a new whole-image eBPF batch.
[Configuration](../../archive/experiments/rt-live/memory-helper-20261019-01-data/configuration.csv),
[failed pair](../../archive/experiments/rt-live/memory-helper-20261019-01-data/failed-locking.csv).

The deeper four-name C cut compiles/admits/prepares three roots:the two syscall
exports and vm_munmap. The original __vm_munmap implementation still refuses
current_task storage binding before verifier entry. Borrowing P's newer type
producer does not clear this inline-source obligation;no pointer trust or
storage right is invented. A first host intake had used a borrowed extractor
without --direct-call-closure;using RT's compatible retained extractor repairs
that setup failure. All actual compiler binaries and these failures remain.
[Source stages](../../archive/experiments/rt-live/memory-helper-20261019-01-data/source-outcomes.csv),
[actual identities](../../archive/experiments/rt-live/memory-helper-20261019-01-data/identities.csv).

The attempted three-export require_all selection refuses vm_munmap at cold
link with ENOENT/missing_native_entry. Neither valid syscall graph partially
publishes;both histories remain empty,exec refuses and rollback reports empty
history. vm_munmap actually has a native ELF body,and the host already found its
BTF FUNC before calling L1. The task-view substrate in this kernel binds only
actual syscall-table entries (`kernel/kernel/ebpfos/views.c`);vm_munmap is
not one. This is a per-task routing limitation,not evidence that its native
body is absent. Native disassembly also shows no direct calls to vm_munmap:
the observed ELF-loading callers call __vm_munmap after wrapper inlining.
This run adds **no vm_munmap execution credit and no covered-through-linked-
caller credit**. The accepted two-export catalogues are an explicitly smaller
component derived from the retained live refusal;require_all remains enabled.
[Refused component](../../archive/experiments/rt-live/memory-helper-20261019-01-data/missing-entry.csv),
[native callers](../../archive/experiments/rt-live/memory-helper-20261019-01-data/native-callers.csv).

There are **nine KVM boots**:three source-admission boots,the failed locking
pair,the refused three-export pair (its native arm succeeds alone),and the
final accepted pair. The paired native oracle is a separate boot of the same
L1-enabled image without replacement,not a fresh upstream-stock kernel.
Kernel pin28f4a530b0,Clang/LLVM18.1.3 and the inherited2,048-subprogram cap
versus upstream256 remain unchanged. No kernel source/gitlink,verifier,
KOperation or budget changes occur. The final image hash is recorded in the
adjacent identities and boot tables. Original/eager are the existing demand
versus eager-population policies;munmap is identical source in both versions.

Full PoCs5/6 remain **unaccepted**:the original native VMA helper still owns
state-changing allocation/unmap logic and Linux synchronization/lifetimes;
SQLite owns shared-write undo;the resource runtime is native bootstrap C.
There is no independent admitted mutable writer,arbitrary-function per-task
routing,layout migration,queued callback proof or physical code retirement.
The earlier one-export immutable SQLite7.05%/7.35% benefit and losing tails stay
separate. This run supplies no new price or zero-overhead claim. The next
substantive boundary is that writer/context contract and general task routing;
additional controls on these wrappers would not close those gaps.

Generate the workload data with the existing public planner,then execute:

```sh
python3 experiments/rt-live/sqlite-named/mutable_plan.py \
  --inputs MATCHING_INPUTS --application APP --database DB \
  --crash-writer --effect-trials --inverse-failures --memory-unmap --out PLAN
python3 tools/rt.py run --plan PLAN/plan.json --work FRESH_BUILD --out RUN --guest-jobs 2
python3 experiments/rt-live/memory-helper/analyze.py \
  --raw results/rt-memory-helper-20261019-01 \
  --out archive/experiments/rt-live/memory-helper-20261019-01-data
```

The final host attribution/ownership controls and offline prior-run readbacks
are recorded alongside the raw commands. The previous single-export inverse
and previous two-export read-only runs each retain26 byte-identical core CSVs
under the current readers;no guest is rerun for those controls.

Landed component evidence: `150431211`. After that commit reached origin/main,
retired20,494 own completed regular files and46 symlinks,
1,646,226,907 logical bytes. CRC/member-SHA-checked inputs.zip and
outputs.zip remain under the raw directory. All38 core CSVs reproduce exactly
from extracted outputs before and after deletion,with zero new compiler/KVM
calls. The inputs retain actual image/candidate/controller/client/database bytes,
frozen compiler and image-builder sources,source stages and native configuration.
Rebuilding the discarded native base requires the retained configured Linux
source and recorded make/configuration commands. Restore executable modes and
actual symlinks for fresh KVM replay.

The largest inactive older output archive,
results/rt-memory-component-20261019-01/outputs.zip (34,302,070 bytes),also retires
after its pushed26-CSV readback. Its input archive and all committed analyses/
extracts remain;complete historical output replay is retired. Combined removal
is20,495 regular files/46 symlinks and
1,680,528,977 logical bytes,not net physical disk savings.
Both remaining RT roots are below3GB. [Step cleanup](../../archive/experiments/rt-live/memory-helper-20261019-01-data/retirement.csv),
[older output](../../archive/experiments/rt-live/memory-helper-20261019-01-data/older-output-retirement.csv).

On the later complete-policy step `aa461de22`, retired this run's pushed
outputs.zip (55,608,678 bytes) after all 38 core CSVs reproduced byte-for-byte.
The analysis and extract remain committed;inputs.zip remains. Earlier statements
about retained complete raw-output replay describe the pre-retirement state:
this old output archive is no longer present. See the later
[retirement receipt](../../archive/experiments/rt-live/memory-source-20261019-01-data/retirement.csv).
