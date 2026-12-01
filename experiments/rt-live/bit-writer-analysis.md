# Restore lowered locked-bit write authority and link the real entry

**2,518 functions jointly linked in place (+1)**:2,473 outside L1,45 L1;
scheduler272 and canonical BusyBox149/1,012 unchanged. The new entry is
`tty_unthrottle`. Both full-cohort KVM boots retain all2,517 previous entries,
use21 publication/rollback journals,and restore2,518 after normal completion
or injected workload failure. Errors,load refusals and cold refusals are zero.
All186,202 actual target-byte checks match;all7,551 preceding object/IR/authority
references remain byte-identical before and after every boot.
[Arms](../../archive/experiments/rt-live/image-intake-data/batch-38/arms.csv),
[byte-check parts](../../archive/experiments/rt-live/image-intake-data/batch-38/entry-byte-parts.csv),
[retained triples](../../archive/experiments/rt-live/image-intake-data/batch-38/retained-triples.csv),
[scopes](../../archive/experiments/rt-live/image-intake-data/batch-38/coverage-scopes.csv).

The existing emitted object failed four Batch37 loads at26 processed
instructions:EACCES,missing eight-byte authority for tty_struct.flags at376.
Its already-lowered locked BTR retains a checked bit64 descriptor and exact
write footprint,but field discovery recognized only three-operand atomics.
The [generic decoder](../../tools/componentizer/idioms/atomic_memory_footprint.h)
now recognizes existing locked BTS/BTR recipes through their actual image
prototype,descriptor/payload and memory operand. Existing binding/BTF leaf
checks derive the destination row before load. The field table changes from
flow_change436/4 alone to flags376/8 plus that original row. The ordinary
component pipeline already joins these generated rows automatically;there is
no per-function binding configuration,new KOperation or source replacement.
The exact previously refused object and IR remain unchanged. Both copies now
verify at61 processed instructions under the unchanged1,000,000 limit.
[Old refusals](../../archive/experiments/rt-live/image-intake-data/batch-38/preceding-loads.csv),
[new loads](../../archive/experiments/rt-live/image-intake-data/batch-38/recovered-loads.csv),
[field rows](../../archive/experiments/rt-live/image-intake-data/batch-38/field-authority.csv),
[unchanged bytes](../../archive/experiments/rt-live/image-intake-data/batch-38/unchanged-component.csv).

Previous/fixed tools are built from the same frozen compiler closure,changing
only this header. Twenty-six [host controls](../../archive/experiments/rt-live/image-intake-data/batch-38/controls.csv)
cover both locked recipes,missing/readonly/wrong footprints,unknown/unlocked
recipes,descriptor disagreement,misalignment,negative/outside addresses and a
pointer slot. A pointer slot can retain a destination-only loading declaration,
but gains no ordinary scalar writer fact. The first test wrongly expected no
such destination row;its actual output is retained and that test expectation
was corrected. No stored-value,nullability,reference,lifetime or bound fact is
inferred. No verifier,JIT,budget,interpreter,cache,kernel image or hot-path code
is changed. The existing NULL-use consumer also shares this decoder;this run
rebuilds the field-table tool,not that consumer plugin.

The full-cohort retained stty workload passes2/5,719/5,722 complete blocks in
separate native/normal/forced boots;normal has two complete blocks after final
publication. Every complete body equals native. The forced116-byte tail gets
no completed-block credit. Its counter records zero calls to the new entry.
A separate native/compiled BusyBox microcom diagnostic also records zero:
TCSETSF flushes the line discipline without traversing tty_unthrottle.
Those linked/zero-hit results remain distinct from observed execution.
[Workload](../../archive/experiments/rt-live/image-intake-data/batch-38/workload.csv),
[route negatives](../../archive/experiments/rt-live/image-intake-data/batch-38/terminal/route-negatives.csv).

The next focused16-entry TTY run uses an ordinary
[terminal client](terminal-input.c):open the terminal,tcgetattr,four
`tcflush(TCIFLUSH)` calls,then verify unchanged settings and close. BusyBox
[stty/save/restore](tty-flush-workload.sh) surrounds each call group. These are
Linux's normal ioctl callers,with no test entry or special framework route.
Separate native/normal/forced KVM boots pass,restoring all16 entries with160
matching target-byte checks. Observers count32 native calls and56 compiled
calls to tty_unthrottle:48 in normal copy2 and8 in forced copy1. They are
counts,not latency samples. Complete blocks are2/60/50,containing32/960/800
checked flush calls;each completed block equals native. The forced349-byte tail
gets no complete-block credit. Reaping reaches ECHILD before binding restoration
and program release in both cohorts. These16 names overlap the2,518,so there
is no second count gain or joint-residency claim for their hit interval.
[Entry counts](../../archive/experiments/rt-live/image-intake-data/batch-38/terminal/recovered-entry-calls.csv),
[terminal workload](../../archive/experiments/rt-live/image-intake-data/batch-38/terminal/workload.csv),
[cycles](../../archive/experiments/rt-live/image-intake-data/batch-38/terminal/cycles.csv),
[retirement order](../../archive/experiments/rt-live/image-intake-data/batch-38/terminal/workload-retirement.csv).

Runtime workload inputs now accept arbitrary application files by basename,
without replacing controller inputs. The collector's first readback encountered
SameFileError because the ready object already occupied its canonical path.
It now preserves same-file artifacts,including optional reports. Only host
collection repeats;no KVM boot or verdict is relabelled. Exact failed readback
and corrected outputs remain archived. The WK evidence reader now consumes
nested complete workload cohorts as scoped hit witnesses;it keeps the latest
joint2,518 cohort for residency. Its existing acceptance checks still require
native comparison,normal/forced restoration and actual target bytes. Two reader
regressions retain that distinction. RT supplied this minimal reader piece
rather than waiting for another workstream.

Static [code readback](../../archive/experiments/rt-live/image-intake-data/batch-38/code-counts.csv) retains the
62-instruction/222-byte JIT root,21-instruction/85-byte native root,three aligned
callers and their dumped call paths. The metadata repair adds zero component
bytes;it does not remove the existing native/compiled instruction gap. Per-call
median/tail remain unmeasured. Existing direct binding/quiescence machinery is
unchanged;the per-process task-table/indirect path remains separately unpriced.
Layouts stay unchanged. General PoCs5/6 remain unaccepted with their earlier
closed timebox unchanged;this is not joint effect rollback,layout migration,
or compatibility of two different stateful algorithms. Usefulness2 retains its
prior5.58%/6.35% scope,with no new timing study or whole-image compilation batch.

All eight boots use the same retained four-vCPU/2GiB KVM Linux7.1.8 build358
image. Native runs separately on that L1-enabled image,not a separately built
stock kernel. LLVM/Clang18.1.3 and historical L1/verifier extensions remain;
no upstream-stock-verifier identity is claimed. The source object,manager,
SDK and execution image retain their prior identities. A frozen named union
readback is2,625→2,626 with this one previously absent name;it is not one
jointly resident cohort. Scheduler and BusyBox denominators do not move.
[Images](../../archive/experiments/rt-live/image-intake-data/batch-38/images.csv),
[union readback](../../archive/experiments/rt-live/image-intake-data/batch-38/headline-readback.csv).

Raw:`results/rt-bit-writer-20261018-01/`,also reachable as
`results/rt-image-intake-20261017-01/batch-38/`.
`inputs.zip`/`outputs.zip` retain the frozen compiler/runtime closure,old object,
actual guest/JIT/native outputs and commands. `terminal-inputs.zip` and
`terminal-outputs.zip` retain the ordinary client,updated runner,negative
microcom route and all focused outputs. Initial host collection/test/setup
failures remain distinct from successful guests. Canonical
`current-functions.json.gz` and artifacts export the next2,518 cohort.
Expanded owned duplicates retire only after this analysis and CSVs are pushed.

After `17d39f7de` was pushed,[retirement](../../archive/experiments/rt-live/image-intake-data/batch-38/retirement.csv) removed 41,697 completed owned files/317,149,184 allocated bytes. The pre-deletion inventory and hashes remain under raw cleanup/. All7,610 retained canonical/archive/image references stay hash-identical;all four replay ZIPs pass CRC. No live reader or foreign path was removed. Deep raw directory citations above now identify retired expanded outputs;the exact archives,canonical2,518/16 manifests and two RT build roots remain.
The verified field-tool binary is also retained at `.build/rt-whole-scheduler-20261016-01/image-intake/tools/field-tool-bit-writes`,byte-identical to `inputs.zip:tools/field-tool-fixed`,for the next scoped preparation. The older frozen tool names are unchanged.
