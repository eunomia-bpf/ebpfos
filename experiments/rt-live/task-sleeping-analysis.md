# Real sleeping per-process frames and six additional linked entries

Two process groups now run different O0/O2 versions of one ten-export component,
including a real sleeping `pause` body, on one four-vCPU KVM kernel. Six exports
are newly linked at their actual syscall entries: `getuid`, `geteuid`, `getgid`,
`getegid`, `pause` and `restart_syscall` (all `__x64_sys_` wrappers). This is
same-source specialization, not two different stateful algorithms.

The bounded seven-offer intake repairs two generic blockers: missing callable
BTF for optimized table wrappers, and a cold ABI audit comparing nested layouts
of an entirely unused erased argument. All seven original functions then emit
and load. Six publish in syscall context and all six execute; aliased
`ni_syscall` remains native with `-ENOTUNIQ`. No verifier analysis, budget,
interpreter, JIT, kfunc registration or kernel source changes were made.

| Count scope | Before | After | Meaning |
|---|---:|---:|---|
| Historical named union at frozen coverage revision | 2,475 | 2,482 | Six new names plus reconciliation of previously executed `__x64_sys_time` |
| Common cohort, separate runtime358 guests | 2,443 | 2,450 | Batch32 already pushed; this task-image experiment does not add to that jointly active count |
| Task component per group, separate task image | 4 | 10 | Two versions coexist; twenty loaded target graphs |
| Common scheduler / canonical BusyBox | 272 / 148 of 1,012 | unchanged | None of these six new names belongs to the canonical BusyBox list |

[Functions](../../archive/experiments/rt-live/task-sleeping-data/functions.csv),
[count scopes](../../archive/experiments/rt-live/task-sleeping-data/named-scopes.csv) and
[canonical executable/field/IR artifacts](../../archive/experiments/rt-live/task-sleeping-data/canonical-artifacts.csv).
The frozen 2,475-name CSV was captured **after these boots, before report
publication**, at `c50239971a707c03309e250e89a4ace398289e8f`. Its missing `time`
row is reconciliation of earlier task-context evidence, not a seventh new
activation. This report supplies the seven union rows for WK reconciliation;
it does not claim 2,482 entries active on one image.

## Generic repairs and refusals

The native LLVM wrapper for `pause` has an unused register-frame argument but
its debug scope names the inlined zero-argument `__do_sys_pause`. Its ELF symbol
exists while its BTF FUNC does not. The actual homogeneous syscall table retains
the correct callable pointer prototype inside an exact offset-zero storage
wrapper. [The new generic tool](../../tools/componentizer/native_set/complete_table_entry_types.cpp)
checks that retained table type, table extent, actual ELF cell/function address,
physical C ABI and unused pointer arguments. It appends missing FUNC records
without changing existing type/string prefixes: seven tables, 535 direct entries,
514 existing entries and 21 missing interfaces retained; type-count including
void 78,254 to 78,275. These 21 records are metadata, not 21 admissions,
registrations or activations. [Table receipts](../../archive/experiments/rt-live/task-sleeping-data/retained-table-types.csv).

The unchanged native machine object/archive is relinked using the existing image
builder. Strict final storage resolution matches 10,767 coordinates in ten
sections, moves/retires none. The entire old/new `.BTF_ids` section is
byte-identical, including every existing kfunc flag. The prior exact context
contract JSON is reapplied before the final storage/boot link. Kernel source is
pinned `b63b2cdf8c92bcc0b778fb789e5c374cb1f89d22`; the guest identifies Linux
7.1.8, Clang/LLD 18.1.3. No new KOperations were added. This is a task-image
metadata rebuild, not a whole-image compilation/admission batch.

The [entry ABI audit](../../tools/componentizer/component_link/entry_abi.cpp)
now accepts a wholly unused physical i64 address of a complete object when its
nominal kind/name, qualifiers/tags and allocation extent agree. It does not
require unrelated nested field layouts for a register with no uses, rewrite any
IR, grant pointer capabilities, or bypass field authorities. Used arguments keep
the previous full check. Seven source units remain SHA-identical while same-header
before/after binaries change seven `logical_argument_layout` refusals to seven
successes. Twelve paired host controls (24 results) retain refusals for a used
word, nominal/kind/extent/qualifier mismatch, pointer width/address space and
wrong physical form. Pointer/pointee typedef positives pass only after the rule.
[Audits](../../archive/experiments/rt-live/task-sleeping-data/entry-abi-audits.csv),
[controls](../../archive/experiments/rt-live/task-sleeping-data/unused-address-controls.csv).

Four host-only mutated definitions (used pointer, fastcc, byval, return width)
and one wrong actual table target are refused while unrelated missing types stay
retained. Reapplying to the completed image appends zero. The final null-error
path rejects an ELF without BTF; its positive output is byte-identical to the
actually relinked BTF. No mutated body or table is offered, loaded or executed.
[Table controls](../../archive/experiments/rt-live/task-sleeping-data/table-controls.csv).

Fourteen real KVM cold cases all load and release their target graphs. Syscall
publication accepts six and refuses aliased `ni_syscall` with -76. Native-entry
publication retains the existing implicit-RCU guard (-95) for the four credential
getters, refuses the alias with -76, and accepts pause/restart. These outcomes
select the six new syscall exports automatically from the successful rows.
[Cold results](../../archive/experiments/rt-live/task-sleeping-data/cold-contexts.csv).

The raw archives retain the failed source/image preparations: intake initially used the target
image as its source identity, causing instruction-binding/source-field refusals;
restoring the actual runtime358 producer image exposed the unused-formal class.
Other host diagnostics were observed in the terminal during preparation (their original terminal output was not retained): a provisional system pahole lacked `--btf_features`; an ad hoc ctypes reader
then segfaulted on its absent output. Neither diagnostic is admission evidence.
The preliminary metadata image without restored context flags was never booted.
A default eight-export manager/client sizing mismatch was caught before the main
runs; both actual main binaries are built with ten exports. The cold client uses
its exact separate eight-export manager. One attempted no-BTF host negative used
a BPF ELF that actually contained BTF, correctly adding zero table types; the
final `/bin/true` control exercises the missing-BTF path.

## Actual frames, shared aliases and lifetime rollback

Six primary boots compare original native Linux, rebuilt native Linux and compiled
versions, each with signal-return and SIGKILL arms. All controllers return zero:
291 passing functional rows, twelve exact BusyBox blocks (eight file-copy/compare/
read/remove iterations each), twelve real S-state `SYS_pause` sleepers and four
compiled stack witnesses. Both native roles have no BPF frame. Both compiled
roles show `bpf_prog_*___x64_sys_pause` above `do_syscall_64` and syscall entry.
[Arms](../../archive/experiments/rt-live/task-sleeping-data/arms.csv), [functional rows](../../archive/experiments/rt-live/task-sleeping-data/functional.csv),
[BusyBox](../../archive/experiments/rt-live/task-sleeping-data/busybox.csv), [sleeping witnesses](../../archive/experiments/rt-live/task-sleeping-data/sleeping.csv).

Each group owns a separate immutable ten-root version and shares real kernel
state. Work exercises priority queries, identity, restart/EINTR, valid and invalid
time stores, and shared memfd mmap/write/munmap. Two aliases see exact `AB` bytes
before and after restoration/death. BusyBox descendants finish before the sleep
witness. The two compiled primary boots observe 112 entry calls: 44 known explicit
calls across forty PID/export cells, plus 68 BusyBox-lineage calls. Every one of
the twenty version/export cells executes in each compiled boot.
[Explicit routing](../../archive/experiments/rt-live/task-sleeping-data/explicit-routing.csv),
[all observations](../../archive/experiments/rt-live/task-sleeping-data/observed.csv).

All target producer/view descriptors close; inherited observer references close
in both children. Parent observers snapshot counters and detach while both actual
BPF pause frames sleep. Only the selected task then retains each target graph.
SIGUSR1 wakes group0; it checks its results and self-restores to native. Its ten
graphs retire while the peer stays asleep and its ten stay live. In the signal
arm the peer then restores and all target graphs retire before task exit. In the
kill arm SIGKILL unwinds the peer; WNOWAIT confirms its killed zombie, whose ten
graphs remain live. Reaping then releases all ten. Four non-oracle primary boots
pass 280 graph observations and retire eighty loaded target instances. Only
ENOENT means retirement; unexpected lookup errors fail. Eight invalid-index
publication controls reject with -91.
[Graph observations](../../archive/experiments/rt-live/task-sleeping-data/leases.csv),
[admissions](../../archive/experiments/rt-live/task-sleeping-data/admission.csv), [refusals](../../archive/experiments/rt-live/task-sleeping-data/refusals.csv).

This is binding/code-lifetime rollback preserving already committed alias writes,
not effect undo. The original shared task/runqueue/mm layouts stay in place.
[Seven explicit compatibility obligations](../../archive/experiments/rt-live/task-sleeping-data/compatibility-obligations.csv)
record representation, synchronization/lock order, ownership/lifetimes, callbacks,
in-flight calls, migration and rollback, including what this bounded check does
not establish. Native implementation/locking is still shared beneath mmap.

## Static call-path evidence and remaining costs

One additional compiled signal boot captures all twenty actual emitted roots and
the same-guest kallsyms, with 56 functional rows, two exact BusyBox blocks, sixty
graph checks and twenty final releases. Its results are separate from the six
primary totals. Dumps include the original/rebuilt native syscall caller,
switch/table path, ten roots, schedule and scheduler body. [Every decoded
instruction](task-sleeping-data/instructions.csv),
[counts](../../archive/experiments/rt-live/task-sleeping-data/code-counts.csv), and
[resolved emitted call/branch targets](../../archive/experiments/rt-live/task-sleeping-data/code-edges.csv).

The two cold rules add zero call-path instructions. Existing task dispatch still
loads the selected table and calls its resolved entry indirectly, so the user's
zero-per-call-addition target remains unmet. Source O0/O2 root static counts are
49/37 for each priority query (native16), 90/84 mmap (native14), 52/43 time
(native15), 47/36 each credential getter (native8), 79/73 pause (native22), and
27/23 restart (native5). These are whole-root counts, not executed-path latency.
Pause retains an extra JIT frame, register moves/spills, two expanded global
address-range checks and bounded-loop/may-goto control; getters retain two
expanded address checks and a pointer-validity trap. Native pause uses two
RIP-relative tracepoint loads; emitted code materializes globals and performs
range tests. Calls resolve to existing schedule/tracepoint/may-goto and checked
native-boundary functions. This step does not remove those existing checks or
claim native-equivalent instruction cost. [Metadata identities](../../archive/experiments/rt-live/task-sleeping-data/native-metadata.csv) and [per-function cost cells](../../archive/experiments/rt-live/task-sleeping-data/per-call-cost.csv) retain these boundaries. No new timing study was run; median,
tail and per-call costs of all ten functions remain unknown.

## Acceptance and retained evidence

PoCs #5 and #6 remain **unaccepted**. The previously missing selected sleeping
frame and task-only lifetime witness now exist. Joint two-layout/effect rollback
with queued descendants and source inverse/lifetime contracts remains open;
two genuinely different stateful algorithms and arbitrary worker/IRQ interleaving
are also open. O0/O2, shared committed alias writes and syscall-policy queries do
not meet those criteria. The fixed six-hour review deadline is 21:26 UTC on
2026-10-17; this step was completed and reviewed before it. No agent-evolution
acceptance is claimed. The rule already applies to this bounded source-table cut
and moves actual task-entry coverage by six; no whole-image batch was run.

Raw execution/build/failure outputs are under
`results/rt-task-sleeping-20261017-01/`. [Replay archives](../../archive/experiments/rt-live/task-sleeping-data/archives.csv)
retain exact tools, same-header before/after sources, actual O0/O2 objects,
manager capacities, field authorities, failed attempts, commands, eight KVM arms
and dumps. [Native member reuse](../../archive/experiments/rt-live/task-sleeping-data/native-reuse.csv) and
[prior archive identities](../../archive/experiments/rt-live/task-sleeping-data/retained-native-archives.csv)
retain byte-identical native IR/machine/archive members in the prior replay;
[actual new images](../../archive/experiments/rt-live/task-sleeping-data/execution-images.csv) stay separately
addressable. Canonical ten-root objects/IR/fields are retained outside the build
tree. Raw expanded duplicates and completed owned builds retire only after this
analysis and CSVs are pushed.

The canonical [WK named-union reader](../../tools/eval/whole_image/linked_coverage.py) now
consumes the generic sleeping-task receipts directly, checking actual PID/export
calls, publication targets, native oracles and observer-free retirement stages.
The complete receipts accept ten exports; five host-only receipt mutations
(zero calls, missing BPF witness, premature peer release, failed oracle and zero
publication target) reject. [Reader controls](../../archive/experiments/rt-live/task-sleeping-data/coverage-reader-controls.csv).
Its [canonical union readback](../../archive/experiments/rt-live/task-sleeping-data/coverage-union.csv) records
**2,482 named linked functions**, scheduler286, BusyBox150/1,012; the common
cohort remains2,450/scheduler272/BusyBox148. These distinct scope counts were
reconciled from committed evidence with zero new compiler or KVM calls.

After `83d2f7a8b` and the runtime step were pushed, [retirement](../../archive/experiments/rt-live/task-sleeping-data/retirement.csv) removed 12,187 completed owned files/940,679,168 allocated bytes across 10 build/raw/dump paths. This inventories owned allocated blocks, not net filesystem recovery (some tools were hardlinked). Every expanded raw file was byte-checked against `outputs.zip` before deletion. All 7,409 canonical common/repair/prior-task/new-task references and 7,453 retained paths, including four execution-image pairs and native/replay archives, remain hash-identical. All retained ZIP CRC readbacks pass. [Checks](../../archive/experiments/rt-live/task-sleeping-data/retirement-checks.csv). No live reader or foreign path was removed. Two reusable RT build roots remain, each below3GiB. Raw directory citations above are historical; exact execution output is retained in the archives.

A real accounting regression followed the first reconciliation: the resident WK
watcher still held its old Python reader and republished2,475 after2,482. The
watch loop now re-execs its original interpreter/flags when its source changes,
only between refreshes after releasing the publication lock. The old watcher
was restarted once while sleeping outside a refresh; the new watch PID reports
2,482 and its canonical reconciliation is pushed. [Readback](../../archive/experiments/rt-live/task-sleeping-data/watch-reload.csv).
The small additional watch replay retains its exact source, restart command and
readback; no compiler, admission or KVM experiment was repeated.
