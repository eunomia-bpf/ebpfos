The shared command is `python3 tools/rt.py run --plan PLAN --work WORK --out RAW`.
See [the command and protocol](../rt-component-runtime/README.md) and
[the global/task port evidence](framework-port-analysis.md). The old scripts
remain compatibility imports for archived runs.

# Generic live function updates

Incoming named forward-declaration addresses can keep a64-bit scalar register
when their complete restored body uses them only in equality/inequality tests.
The logical native pointer type stays separate from the physical word type;
no memory capability or extent is inferred. Dereferences, escapes, arithmetic,
ordering and unknown consumers refuse, retaining the original module.
[BusyBox native ABI rule and switch](busybox-abi-analysis.md) covers
`generic_fillattr` and `inode_init_owner` through the common framework.

`ondemand_collect.py` extracts every failed physical load into
`load-refusals.csv`: arm, copy, return code, raw log, last checked global,
instruction, operation/native call target, final diagnostic and processed/limit
counts. It reads the checked path after global validation or root-context
initialization, so the static disassembly and earlier prototype warnings do not
become the reported stop. Missing checked-path evidence stays blank. This is
diagnostic extraction and changes no admission or publication decision.
[Eight scheduler logic roots](pointee-logic-analysis.md) retain seven actual
refusals and one native-result refusal; linked in place remains364/261sched.

`ondemand_prepare.py --body-only` compiles callable providers through the
ordinary source C export and checked linker without requiring a replaceable
native entry. Its `compiled` rows can supply `--provider-manifest`; they carry
no verification or activation claim and the runtime ignores them as entries.
Native entry ABI restoration applies when preparing an actual replacement;
compiler-private bodies retain their source call ABI. All imported bodies and
their original write declarations still undergo the caller's normal verifier
check. [Scheduler provider bodies and entry contracts](../../archive/experiments/sch-file-link/body-providers-20261016/analysis.md)
records77 callers,27 additional emissions and278 bindings together, including
236 scheduler entries; per-file counts and the unchanged42 entry contracts
are retained separately.

The current [checked C import join](c-import-analysis.md) links185 entries
together (scheduler143 plus42 others), including52 canonical BusyBox members.
The existing `compiled-imports` tool checks the complete retained C source ABI
before resolving an optimizer-selected Fast call to a C provider. The component
builder discovers that tool next to `export-abi` or accepts `--compiled-imports`
and requires it for needed providers. [Checked provider packets](../../archive/experiments/sch-file-link/provider-abi-20261016/analysis.md)
retain original SSA pointers and source positions before LLVM joins definitions;
on-demand preparation keeps available providers out of native import until that
join. Native and unresolved compiled packet interfaces retain their refusals.
No per-function setup or runtime adapter is added. Timings and individual execution hits remain unmeasured.

The preceding [needed-provider closure step](provider-analysis.md) links184
entries together (scheduler143 plus41 others), including51 canonical BusyBox
members. `component.py` and `ondemand_prepare.py --provider-manifest CURRENT`
resolve missing compiled definitions using ordinary LLVM linking. Existing
owner tables stay with their imported definitions; all normal ABI/closure
audits and kernel checks remain. Incompatible packet/convention imports still
refuse. The call path gains no adapter or runtime lookup.

The earlier [on-demand scheduler arrival and distinct-version step](arrivals-analysis.md)
links182 entries together (scheduler141 plus41 others). Manifest rows may carry
`next_object` and `next_fields` together to prepare a distinct second version;
the first and second objects each use their own authority table. The current
L1 pair interface requires the named root's BTF ordinal to match in both
objects. Existing same-object rows remain supported. Ten actual optimized
versions switch in one KVM guest; unresolved arrivals retain native entries.
Per-call costs and individual execution hits remain unmeasured. The following
sections retain earlier experiments and their limits.

The current target is [the complete scheduler module](module-analysis.md):
all827 originals enter one source unit with its owned data/tables. The real
compiler passes boundary and assembly lowering, then refuses328 unbound live
allocations in the real-global stage. Whole-module functions active together
remain0/827; the historical partial group remains135. No new timings ran.

One C++ adapter and one compiled C publication manager consume WK verdicts.
There are no Linux function names, function-specific drivers, or handwritten
argument lists in the framework. The first measured scope is the union of
WK's scheduler and BusyBox own-body admissions. [Results and limits](analysis.md)
and [per-function verdicts](data/functions.csv) distinguish preparation,
actual entry admission, execution, and differential failure.
The [entry-cost follow-up](inline-analysis.md) removes an avoidable source
call and measures steady calls with BPF statistics disabled.

`tools/componentizer/component_link/live_entry.cpp` accepts a compiled source
member and the execution kernel's BTF. It checks the logical source signature,
record layout, physical arguments and result against that entry, reconstructs
the compiler's scalar argument packets, then emits
one context adapter containing the unchanged compiled body through ordinary
LLVM inlining. If a source pointer is forwarded to an external pointer
consumer, the compiled call boundary retains its checked input contract.
The original definition remains unchanged. Its name comes
from the verdict table. Other members stay ordinary subprograms. Existing native
imports retain their registered kfunc checks; unbound live storage refuses.
Already-lowered instruction descriptors must still name their actual execution-image
primitive; stale numeric bindings refuse. An optimized second compilation supplies
the candidate version.

`runtime/link/compiled/native_function.c` dispatches the same bind/update/remove
requests for every entry. The manager in this directory is C compiled by the
project pipeline into verified eBPF. Preparation owns both program descriptors;
`ebpfos_program_batch_take` transfers them to live-code ownership before
publication. Stale cleanup and close of the currently registered version
refuse. Existing L1 entry replacement changes the native function's entry and
waits for old callbacks before completing update/removal. Ordinary source
calls read no publication journal and perform no symbol lookup.

The C++ controller prepares ELF/BTF and transports cold requests. The existing
kernel callers execute the replacement; there is no private source test-run.
Python selects artifacts, builds, launches KVM guests and extracts reports.
The same BusyBox script runs for every function. Native and compiled arms boot
separately. A completed workload with no program calls receives no execution
or source differential credit. This is a bounded OS-observable differential,
not a proof for all function arguments.

Execution counts are collected before a further steady-version workload with
BPF run statistics disabled. Counter snapshots confirm accounting stays off;
the version binding is unchanged. Native and compiled guests use the same
function-graph observer at the original entry. The report separates actual
program execution from entries with workload-window timing samples, and leaves costs
unavailable when either arm has no samples. Required BPF execution-context
and recursion bookkeeping still contributes to measured call cost.

Build the adapter with `build.py --tool-only --work WORK --out RAW --libbpf LIB`.
Run `prepare.py --verdict TABLE [--verdict TABLE] --units UNITS --tool TOOL
--btf EXECUTION_BTF --elf-plugin PLUGIN --field-tool FIELD_TOOL --work WORK
--out RAW`. An optional machine-generated `--unit-manifest` joins saved source
artifacts by symbol when their WK run uses different row IDs. Missing source
IR is reported; it is never replaced with a substitute body.

Preparation writes a common `live_limits.h`, sizing owned buffers from ELF
extents. Build the manager/controller with `build.py` using that same work
directory and its `--compiler-run`, `--btf`, `--elf-plugin`, `--features`,
`--asm-table` and `--libbpf` inputs. These storage sizes do not alter verifier
limits. Place the execution image at `WORK/image/arch/x86/boot/bzImage`.
The [matching-image follow-up](matching-analysis.md) retains selected compressed
scheduler units and rebuilds the native L1 dependencies together. `build_image.py`
selects the needed native registrations with their argument, alias and prototype
metadata intact. It freezes source/header inputs, replays saved native compiler
commands, and rebuilds objects whose saved dependencies include changed headers.
The linker regenerates registration objects from the selected declarations;
unchanged native objects remain in the retained archive. This is an L1 native
image build, not an eBPF whole-image batch. Source intermediates may be `.bc.gz`
entries in the symbol manifest; only selected derived units are decompressed.

`preflight.py` performs scoped, load-only KVM checks. `run.py --preflight
PREFLIGHT/results.json.gz --work WORK --out RAW` runs all freshly admitted
entries by default, using separate native/compiled guests in slices of at most
20 members per arm. `--start`/`--count` select a smaller scope. Each function
still activates alone; automatic slicing does not imply joint publication.
`extract.py --reports PREPARATION/reports.json.gz --preflight
PREFLIGHT/results.json.gz --pair PAIRED_RAW --out CSV_DIRECTORY` reports
execution, differential failures, ownership checks and call distributions.
All raw guest output is compressed. See the analysis for the retained compiler,
image and source artifacts needed to reproduce this particular measurement.

This step updates code with unchanged layouts. It runs one replacement at a
time. Joint direct linking/publication of several components, source effect
ledgers and all-user layout migration remain separate runtime obligations.

The [linked scheduler route](publication-analysis.md) prepares all 135 retained
members as one library through `component.py`. Its `--publication-pass` input
selects the common BTF publication-argument stage before constructing the one
load-only root. Linux globals use their actual native storage, and source
write declarations survive physical ABI lowering. The complete library has
zero active entries: its complete 842-row authority table exceeds the current
256-record L1 transport cap. The checked body prefix, whole-set refusals,
caller controls and unavailable timings remain separate in the linked report.

The [complete-table transport follow-up](transport-analysis.md) removes the
one-page allocation cap in L1 without changing verifier work budgets or store
checks. Twelve KVM controls validate copying and the last record; none executes
source code. `component_link/field_relocate.cpp` preserves exact source write
permissions across equal native storage layouts, with no call-ABI or pointer
fact inferred from them. Thirteen host controls protect that boundary. The
rebuilt native per-CPU area differs from the retained cohort's image, so its
complete table refuses and emits no partial output. Source emission with U's
typed global/per-CPU bindings must precede the next whole-set load. Functions
active together remain zero; per-call costs remain unmeasured.

The [whole scheduler admission follow-up](reemit-analysis.md) resolves retained
per-CPU addresses and existing instruction/native metadata against the rebuilt
image before U's normal typed-global pass and static linking. `component.py`
accepts `--image-link`, `--source-btf` and `--field-relocator` together; these
operate on the complete selected cohort and preserve its source-write table.
All 135 selected scheduler originals now load in one KVM component with all
842 declarations. Functions active together remain zero pending joint direct
binding, native caller/context compatibility and quiescence/rollback. This
load-only result supplies no compiled differential or per-call cost.

The [linked real-entry framework](entry-analysis.md) loads one complete WK
cohort, prepares its native entries automatically and publishes one group.
`component.py --entry-abi TOOL --entry-sites TOOL` emits the read-only ABI and
entry-site plans along with the existing ELF/write table. Build those host
tools with `tools/componentizer/component_link/build-entry.sh OUTPUT`; optional
`KERNEL_SRC` selects the matching frozen kernel headers. This path creates no
per-function adapters.

The final `entry-points VMLINUX ABI_REPORT.json COMPILED_ELF` step also checks
the emitted BTF against the native caller types. Source register compatibility
alone misses lowered fixed-memory parameters and scalarized pointer returns.
Refusals stay in the plan; the remaining entries prepare together. This is a
read-only cold plan, and L1 still checks the actual admitted globals before
publication. The two-input form remains available for pre-emission planning.
The library audit also rejects internal callers whose physical prototype or
calling convention differs from the linked definition. `--largest-closed`
reports those callers and their dependent roots instead of building adapters.

`function_entries.bpf.c` is the compiled cold manager; `native_switch.cpp`
transports requests and runs BusyBox. `function_entries_observe.bpf.c` supplies
removable, task/context-paired observers and automatic pure scalar checks.
Derive `RT_ENTRY_CAPACITY` from the emitted plan's entry count when compiling
these three files. Link the userspace transport with matching static libbpf,
`field_authority.c`, `field_authority_load.c`, LLVM Support, libelf, zlib and
zstd. Put the kernel's authoritative `include/uapi` before tools/system UAPI.
No source-function-specific build options are used.

For independent linking, `entry_build.py --independent --sites MANIFEST`
accepts the retained plain or gzip ready snapshot. Both the controller and
manager use its distinct emitted-name count; refused rows and duplicate
resident observations do not consume slots. Rebuild from the current ready
set rather than carrying a smaller historical transport capacity forward.
The [273-entry single-journal run](single-journal-analysis.md) publishes the
complete ready set at one publication point, with no source-call change.

`ondemand_run.py --build-inputs BUILD_INPUTS.json` builds these two endpoints
from all supplied ready snapshots before launching the guests. The JSON names
the common build dependencies `sdk`, `libbpf`, `authority` and
`authority_load`, plus an optional `source` directory; relative paths resolve
beside the JSON file. Distinct emitted names across snapshots determine the
capacity, so later arrivals and duplicate observations need no manual size.
This replaces the explicit `--controller`/`--manager` pair for that run.
The [354-entry runtime build](cohort-capacity-analysis.md) checks the resulting
single-journal publication and rollback against separate native Linux.

`cohort_inputs.py --cohort MANIFEST_OR_ZIP SOURCE_BTF AUTHORITY_TSV` accepts
multiple retained WK cohorts. It uses the existing image and field relocation
tools to produce one manifest and authority table in the execution image's
coordinates before `component.py` links them. The first cohort owns overlapping
original names; duplicates and all tool failures remain in the output. Source
IR is read from a manifest's directory or WK's admitted-source ZIP. No function
names or argument lists are configured. Use the complete prepared/terminal
source authority table, with `--btf`, `--image-link`, `--field-relocator`,
`--work` and `--out` selecting the common execution image and tools.

A missing native trace site is an entry-plan refusal. It does not invalidate
direct calls to that function's compiled body. `--live-entries-only` keeps
those bodies inside the library and reports their unbound native entries;
register-ABI and compiled dependency refusals still propagate. The final
emitted BTF and L1 checks remain necessary for every published entry.

`entry_run.py` accepts the image, complete object, field table, entry-site JSON,
controller, manager and observer binaries. Its native and compiled arms run
separately; the failure arm requires whole-set rollback after terminating
BusyBox. `entry_extract.py` checks the journals, actual jumps and JIT prefixes,
and emits every function's admission, binding, timing and differential status.
Raw records remain untracked; the adjacent analysis/CSVs describe their scope.

The [callback-layout follow-up](entry-callback-analysis.md) uses P's checked
image with the same source and framework binaries: **110 functions active
together**, up from 87. `entry_extract.py --pair ENTRY_RUN_OUTPUT` reads
`entry_run.py`'s output directly and derives the accepted set from its journal.
Every original retains a verdict; `sampling.csv` includes omissions and
unmatched events from both arms. Differential mismatches are written to the
extracts before the command exits 3. These observations retain the protocol's
documented drain, retirement and stateful-oracle limits.

The [scheduler compiler-frontier run](frontier-analysis.md) uses generated WK
source selections with `component.py --largest-closed`. Missing compiled
callees and their dependent roots are reported before the remaining set is
relinked; no inside-scheduler native fallback is created. `--c-export TOOL`
emits one C body per entry before publication contracts, without a runtime
adapter. `--live-entries-only` additionally closes the selection over native
register-ABI and text-site refusals. These are preparation filters; actual
whole-object verifier admission and joint activation remain separate results.

With C exports, the load driver uses `--published-contracts`: it chooses
argument producers from the final emitted contract instead of predicting a
future typed contract from a native prototype. Private byte-memory load
fixtures remain load-only; native entry preparation still checks the actual
kernel caller contract before publication.

The [current context-compatible scheduler set](context-analysis.md) activates
103 entries together from a 106-original object, with one group journal and
whole-set rollback. `--without-timed-loops` selects the current bare-entry
interface's compatible subset from audited compiler facts and recorded callees;
it preserves every excluded root and all remaining loop/source checks. Native
and compiled BusyBox runs retain TSC-backed per-function costs and explicit
missing differentials. The full 108-root object's stock timed-loop fixup needs
cold L1 support; its candidate native rebuild remains blocked on two retired
borrowed metadata objects, without changing the executed kernel.

The [emitted-entry follow-up](entry-types-analysis.md) runs **116 entries
together** from 119 originals, selected from WK's newer 193-source cohort.
The emitted type plan enables one group open with zero single-entry probes;
the journal rolls back the whole group on workload failure. It retains
prepared and terminal source authority together, and rejects incompatible
internal physical call interfaces before emission. Eight functions execute in
both copies; per-call windows and the 115 missing function differentials remain
explicit. Build the host tools together when updating this frontend.

The [timed-loop group](timed-group-analysis.md) adopts P's cold support and
retains all 116 entries while adding two: **118 active together**, with
15 compiled functions observed. `entry_run.py --cpu-hotplug` adds ordinary
BusyBox CPU offline/online writes. Optional `--scheduler-load BINARY` runs
generic RR workers built with
`clang-18 -O2 -static experiments/rt-live/scheduler_load.c -o BINARY`.
Both sides use the same workload; no function address or test entry is called.
The report retains configuration-unreachable entries, missing per-call costs,
bounded timing tails and 116 missing function-level differentials.

The [135-entry scheduler refresh](cohort-analysis.md) consumes all234 available
WK admissions and publishes the compatible closed set once. Group-open failure
now stops the whole request. Checked native dispatch without an established
runtime target set remains a closure refusal after a real guarded callback
fault. The common scheduler workload also queries RR intervals and proc stats;
none of these checks substitutes for a captured function differential.

The [preemption-depth observer follow-up](timing-context-analysis.md) pairs
locking functions whose ordinary preemption count changes across the call.
It retains IRQ/softirq/NMI nesting, CPU/task-switch exclusions and separate
native/compiled KVM runs on the same135-entry object. Measurements start at
native/JIT body entries; they do not isolate the binding jump or a full call.

The [scheduler/BusyBox composition step](union-preparation-analysis.md) retains
all source inputs and overlapping-name decisions before linking. When a real
whole-load verifier log rejects an instruction registration or a compiled
fixed-memory typed-write call, `component.py --entry-load-refusal VERIFIER_LOG`
passes that diagnostic to the read-only C++ library audit. With
`--largest-closed`, it reports and removes the affected bodies and their
compiled callers; it changes no surviving instruction or contract. Repeated
logs describe repeated whole-set failures, not per-entry probes. Native entry
site eligibility remains separate from compiled-call closure.

The [BusyBox on-demand arrivals](busybox-link-analysis.md) use
`ondemand_run.py --snapshot BASELINE --snapshot ARRIVALS` with the common
controller, manager, scheduler workload and separate native image. Snapshots
are ordered, immutable completion sets. The [resident rebind step](rebind-analysis.md)
also consumes changed object/authority tuples for existing names: independently
load and resolve every offer, keep the resident on refusal, prepare all accepted
replacements per existing journal and switch once. New names use arrival batches.
All ready arrivals are offered together. `selected.csv` records actual final
objects, active slots and JIT dump prefixes; readers must follow it when a slot
is reused. A loaded offer without the requested BTF export returns ENOENT;
because it made no resolver request, it cannot acquire a new resolver lease
and must not abort other accepted offers in that batch. Uncertain ownership
after an issued request remains a controller error. The code reader follows
applied update receipts even when reloaded source bytes are identical.
The optional cold preparation kfunc is weak: old images keep initial
snapshot support and return EOPNOTSUPP for later rebinds. Direct internal calls
in immutable graphs stay fixed until their callers are re-emitted. Independent object descriptors are
cold resources: after resolution the controller releases libbpf metadata descriptors
and retains program references through quiescence and rollback. It establishes
both userspace descriptor limits from the offered capacity; verifier budgets
and source call paths do not change. Whole-image intake accepts completed WK
verdicts or `ondemand_intake.py --offers TABLE --offer-image VMLINUX`;
per-unit type images and owning write authority reach the same checked linker.
Use `ondemand_prepare.py --discard-intermediates` to retain final triples and
diagnostics after completed children, and `ondemand_run.py --retire-staging`
to remove duplicate launch files after each fully checked export. Original
inputs and compressed raw receipts remain. `--sample-size 16` attaches removable
real-entry observers; their unpaired body/callee spans do not isolate binding
overhead. [Whole-image execution and retention](image-intake-analysis.md)
records the actual counts, refusals and limits. The compiler's library audit refuses explicit poison/undef
control operands and noundef call arguments before publication, reporting
originals/callers through the ordinary closed-subset selection. This catches an
observed real-entry trap; it is not a general proof of source equivalence.

The [private-call compaction](private-arguments-analysis.md) retains181 entries
and removes unused scalar setup from10 programs. `build-entry.sh` installs
`private-arguments`; the component builder discovers it next to `entry-abi` or
accepts `--private-arguments TOOL`. The pass shortens unused integer tails of
closed linkonce-ODR helpers, preserving pointer parameters, source contracts,
selected exports and the helper instructions. Actual JIT dumps show140 static
register clears removed; per-call nanoseconds remain unmeasured. The common
native-entry switch and rollback journal are unchanged.

Per-process task entries are implemented by `task_views.bpf.c` and
`task_views_client.h` on a kernel with the task-view substrate. Publication
accepts ordinary verified program/global/native BTF identities and resolves
syscall slots once. Selection applies to the current task at its native bpf
control entry; fork inherits, exec preserves, and file/task leases retain the
code. Requests to one manager must be serialized; independent tasks can use
independent managers. Component calls enter resolved JIT code directly. The
syscall boundary uses a task-table load/indirect call, whose cost is included
in the [KVM demonstration and limits](task-views-analysis.md).

`task_views_run.py --help` builds the scoped scheduler-query/mmap demonstration
from a canonical emitted-function manifest, both actual kernel images, the
SDK/libbpf/field-authority inputs and explicit work/output/CSV directories. It
runs five serial KVM guests, automatically checks routing/differentials/graph
release and exports sampled costs. It does not supply arbitrary interior
caller cloning, shared-state semantic proofs or live migration. Whole-image
on-demand linking remains independent of this three-export demonstration.


`task_view_trial.h` provides a cold,native-bootstrap owner for one task's trial
selection. It privately retains current/previous descriptors,arms recovery before
dispatch,and requires explicit rollback after an uncertain reply. Commit refuses
after failed begin/restoration;successful commit drops the backup. Close is a
trial to native too: failed replies retain a pending backup, require explicit
rollback, and refuse another close until recovery. Ordinary component calls
never consult this owner. See its serialization/lifetime contract,
[SQLite rollback controls](policy-conflict/rollback-analysis.md) and the
[old-header close regression](policy-conflict/close-analysis.md).
It does not infer shared-state compatibility or undo application effects.
The [shared-FD copied-owner regression](file-owner-fork-analysis.md) adds a cold
creating-task check before any selection or descriptor release. A copied owner
refuses EXDEV; a child may initialize its own fresh owner. The20-byte record
keeps its layout, but initialized is now0 or the creating TID rather than0/1.
Rebuild clients and initialize fresh records; old live boolean records require
draining rather than reuse. Keep the creator alive and callers in its PID
namespace;this is not durable ownership transfer or protection from arbitrary
shared descriptor mutation outside the API.

The cold `rt_file_snapshot` inverse belongs to its capturing task. Fork copies
may not restore or recapture that journal (`EXDEV`); their destructors leave
the parent's shared descriptor pin alone. Use a fresh child snapshot for a new
lease. A copied pin in a private FD table remains until exec/exit. Keep the
creator alive in its PID namespace, serialize operations and quiesce all
aliases. Rebuild with fresh objects; this is not live-journal migration or
ownership transfer. [Reproduced failure and KVM repair](file-snapshot-fork-analysis.md).
