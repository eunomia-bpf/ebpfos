# Derive a live task component without reloading its resident graphs

The verified BPF manager now merges a base component and sparse updates by native
export identity, then publishes one flat immutable task view through the existing
complete ABI/context checks. Cold native bootstrap code reacquires ordinary
program descriptors and releases every temporary descriptor on success or error;
it does not generate or reload target code. The calling task selects only after
the entire publication succeeds. No kernel, verifier, JIT or KOperation changes.
[Runtime](task_views.bpf.c), [transport](task_view_derive.h).

In separate native/compiled four-CPU KVM boots, one group changes from its ten-root
O0 view to an eleven-root derived view while the O2 peer remains asleep inside a
real compiled `pause`. The derived view retains nine base graphs, imports one
already verified peer graph and adds original compiled `__x64_sys_munmap`.
All twenty existing target ELFs are byte-identical; the one additional target is
rebound from the canonical common cohort with the existing image/field linker.
[Unchanged bodies](../../archive/experiments/rt-live/task-derive-data/unchanged-targets.csv),
[exact eleven bindings](../../archive/experiments/rt-live/task-derive-data/derived-bindings.csv).

This moves the per-process component demonstration from ten to eleven real
exports, including mmap and munmap on actual BusyBox execution paths. It adds
**zero new global linked names**: munmap is already in the separately measured
2,450-entry common cohort and the2,482-name union at this step's start. The
parallel bounded WK arrival application is reported separately; it is not added
to the task image's eleven-root active set. PoCs #5/#6 remain unaccepted.

## Actual runtime and native comparison

Both final primary guests return0/errors0: 114 passing functional rows and eight
exact BusyBox blocks (eight file-copy/compare/read/remove iterations each).
The native guest loads no target BPF program. The compiled guest loads21 target
graphs, not another eleven copies during derivation. Its complete manager loads
three times with348,700 processed instructions under the unchanged1,000,000
instruction budget. Duplicate detection and sparse merge run in verified BPF;
only descriptor transport and original ELF loading use the existing native
bootstrap. Both client and manager use the same fresh16-export request-map
layout, now with a separate update array. Existing task/kernel data layouts stay
in place. [Arms](../../archive/experiments/rt-live/task-derive-data/arms.csv),
[functional rows](../../archive/experiments/rt-live/task-derive-data/functional.csv),
[BusyBox](../../archive/experiments/rt-live/task-derive-data/busybox.csv),
[manager admission](../../archive/experiments/rt-live/task-derive-data/manager-admission.csv).

Two separate process groups use CLONE_FILES to share the actual file table while
retaining distinct address spaces; memfd mappings alias the same real file/pages.
The parent exclusively owns cold producer/probe descriptors. Each child has its
own manager to avoid request-map races. Source BusyBox descendants fork/exec and
finish before the pause/retirement checkpoints. Source owners are unreaped and
held at the controller's explicit gates throughout program-ID reacquisition;
this source-ownership precondition is required, not inferred for arbitrary
asynchronous owners.

After both groups select their initial views, all source producer/view
 descriptors close. Both sleep in actual SYS_pause with BPF stack witnesses.
Parent probes snapshot counters and detach; twenty source graphs remain owned
by the tasks. A newly loaded one-export munmap view then supplies the delta.
Failed derivations leave both original BPF frames asleep. A complete successful
derivation produces generation901 with eleven actual fdinfo targets exactly
matching the selected base/peer/new graph addresses. This is an ordinary cold
view descriptor; it is not an SCM_RIGHTS queued-reference experiment.
[Sleeping witnesses](../../archive/experiments/rt-live/task-derive-data/sleeping.csv),
[admissions](../../archive/experiments/rt-live/task-derive-data/admission.csv).

When group0 returns from pause it self-selects the derived view at the native
bpf syscall boundary. The replaced base export retires, while nine reused base
graphs, the peer's ten graphs and the new graph stay live (twenty total).
Restoring the peer retires its nine unshared graphs, leaving exactly the derived
view's eleven. Restoring group0 then retires all21 loaded target IDs before the
tasks exit. There are125 passing graph observations, including five actual BPF
pause-stack witnesses across initial, post-failure and peer-still-sleeping
checkpoints. Only ENOENT counts as retirement.
[Every graph observation](../../archive/experiments/rt-live/task-derive-data/leases.csv),
[stage counts](../../archive/experiments/rt-live/task-derive-data/lifetime-counts.csv).

The added munmap executes once at group0's actual syscall entry, observed in the
new target's compiled-entry counter. Base entry counters are intentionally
removed before task-only lifetime checks; the retained nine and imported peer
export are not sampled after derivation. Their actual published addresses and
functional results are recorded, with this observation limit explicit.
[All observations](../../archive/experiments/rt-live/task-derive-data/observed.csv).
Both aliases retain exact `AB` bytes through composition and restoration. These
are committed effects preserved across binding rollback, not inverse/effect undo.

## Publication failures and ownership

Four actual cold controls pass with no descriptor-count change: invalid final
compiled export(-91), duplicate update(-76), missing final program(-2), and
partial acquisition after exactly three free descriptor slots(-24/EMFILE).
The controller exhausts the real shared descriptor table under its temporary
RLIMIT_NOFILE, frees three slots, runs the request, closes fillers and restores
the limit. The BPF runtime performs no publication until the complete merge is
available; the kernel checks every resulting callable before creating its view.
Any failure closes acquired bootstrap descriptors and leaves selected views
unchanged. [Controls](../../archive/experiments/rt-live/task-derive-data/controls.csv).

[Compatibility obligations](../../archive/experiments/rt-live/task-derive-data/compatibility-obligations.csv)
record representation, synchronization/lock order, ownership, callbacks,
in-flight frames, migration and rollback separately. Same-source O0/O2 and a
source export addition do not establish compatibility of two different stateful
algorithms. The native allocator and locking remain below the memory exports;
worker/IRQ ownership and queued two-layout effect composition remain open.
No semantic compatibility follows from an ABI match alone.

## Costs, diagnostics and replay

No new timing study ran. Existing task dispatch still loads its selected table
and calls the resolved entry indirectly; the zero-addition target for the whole
framework remains unmet. Derivation changes no existing target instruction and
adds no per-call operation. The actual new munmap root has35 instructions/130
bytes versus native8/30; unchanged native do_syscall_64 has152/616.
[Decoded code](../../archive/experiments/rt-live/task-derive-data/instructions.csv),
[counts](../../archive/experiments/rt-live/task-derive-data/code-counts.csv). Per-call medians/tails remain unknown.

The first native diagnostic exits7 before target execution because the pinned
minimal kernel has no networking support, so Unix socketpair transport is
unavailable. Its raw/binary/source are retained. The corrected controller uses
ordinary shared-file-table cloning, with no kernel-config change. An intermediate
native-bootstrap merge version passes native/compiled diagnostics; those boots
and binaries remain separate. The final primary claims above use the BPF merge
implementation and both rebuilt request-layout peers. No failed or intermediate
boot supplies final admission, differential or coverage credit.

Raw: `results/rt-task-derive-20261017-01/`.
[Archives](../../archive/experiments/rt-live/task-derive-data/archives.csv) retain actual controller/header closure,
manager and target objects, field tables, tool binaries, diagnostics, commands,
KVM outputs and code dumps. [Executed source equality](../../archive/experiments/rt-live/task-derive-data/source-closure.csv),
[canonical new target](../../archive/experiments/rt-live/task-derive-data/canonical-artifacts.csv),
[reused image](../../archive/experiments/rt-live/task-derive-data/retained-image.csv) and
[prior complete compiler closure](../../archive/experiments/rt-live/task-derive-data/prior-source-closure.csv).
The pinned task image is unchanged from the sleeping-frame experiment (kernel
B63, Linux7.1.8/Clang18.1.3); all costs and common-cohort scopes stay separate.
Build/raw duplicates retire only after the analysis and extracts are pushed.

After `16dbf159c` and the runtime step were pushed, [retirement](../../archive/experiments/rt-live/task-derive-data/retirement.csv) removed 458 completed owned files/55,554,048 allocated bytes across 3 build/raw/dump paths. This inventories owned allocated blocks, not net filesystem recovery (some tools were hardlinked). Every expanded raw file was byte-checked against `outputs.zip` before deletion. All 7,412 canonical common/repair/prior-task/new-task references and 7,460 retained paths, including four execution-image pairs and native/replay archives, remain hash-identical. All retained ZIP CRC readbacks pass. [Checks](../../archive/experiments/rt-live/task-derive-data/retirement-checks.csv). No live reader or foreign path was removed. Two reusable RT build roots remain, each below3GiB. Raw directory citations above are historical; exact execution output is retained in the archives.

The initial compiled snapshot also confirms22 explicit calls across20 group/export cells;all prior observer-map counters stay identical after detach,while the new munmap counter records1. [Source routing](../../archive/experiments/rt-live/task-derive-data/base-routing.csv). Three retained diagnostic executable duplicates were additionally byte-checked against `inputs.zip` and retired. Total completed retirement is now461 files/69,697,536 allocated bytes. These are owned allocated-block inventories,not net filesystem recovery. Exact diagnostic binaries remain in the input archive. The small cold replay also retains report/retirement recipes.

## Current acceptance attempt closed without acceptance

At2026-10-17T21:14:43Z,before the fixed21:26 UTC deadline,RT closes the
current PoC5/6 attempt without accepting either criterion. PoC5 still lacks
joint queued-descendant,two-layout migration and effect-inverse closure. PoC6
still lacks two different stateful algorithms with source-derived common writer
invariants and kernel-worker/IRQ compatibility. Existing functional and graph
lifetime results above remain bounded evidence;their criteria are unchanged.
[Disposition](../../archive/experiments/rt-live/task-derive-data/acceptance-timebox.csv). The next bounded
verified-arrival application proceeds independently;no coverage gain is credited
to an unaccepted compatibility rule. This disposition adds no execution or cost
claim. Raw decision:`results/rt-image-intake-20261017-01/batch-34/acceptance-disposition.json.gz`.
