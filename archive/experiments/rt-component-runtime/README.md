# Runtime experiment records

The current component interface is documented in [runtime/README.md](../../../runtime/README.md). Matching composition inputs and reports are under [aot/runtime-rungs/](../../../experiments/aot/runtime-rungs/); receipt-backed results are in [docs/function-status.md](../../../docs/function-status.md).

# Shared named runtime entry point

Run from the repository root:

```sh
python3 tools/rt.py run --plan PLAN.json --work .build/RT/step --out results/RT-step
```

The `source` pipeline applies the shared native-text completion audit before
bytecode admission. Constant bodies with unresolved native alternatives,
jump labels or static-call sites remain explicit `native-text-variants`
refusals. The entry importer retains the same audit for independently supplied
verified objects. Older toolkits build this one common LLVM/ELF tool; no
function-specific configuration or extra call-path operation is introduced.
Passing this conservative audit is not a general source-equivalence proof.

The same command can prepare a retained native L1 image when a scoped source
cut needs newer landed support or native declarations:

```sh
python3 tools/rt.py image --base RETAINED_LINUX_BUILD --native-set DECLARED.def \
  --needed-native-set CUT_IMPORTS.def --pahole PAHOLE_1_31 \
  --support-unit kernel/ebpfos/task_views \
  --work BUILD/image --out RESULTS/image --jobs 4
```

`--support-unit` is repeatable for landed L1 units absent from the retained
archive. The builder reuses configured compiler flags, rebuilds every retained
object that depends on a changed frozen header (including Linux’s separately
linked `init/version-timestamp.o`), and links extra support units
through Linux's normal initcall, BTF and boot-image tools. Use `--kernel-revision COMMIT` to replay a recorded committed kernel without
changing the checkout. The optional import subset keeps the selected declarations' argument contracts and context flags.
This command does not compile or admit a whole-image eBPF batch. Feed the output
image and BTF to `source`, then use `run` for named link/unlink/rollback requests.

For a missing-import refusal class, the same image command can select the
existing checked declarations automatically from prepared-function receipts:

```sh
python3 tools/rt.py image --base RETAINED_LINUX_BUILD --native-set CURRENT.def \
  --native-catalog CHECKED_CATALOG.def --import-image CURRENT_VMLINUX \
  --import-refusals RESULTS/source/prepared.json.gz --pahole PAHOLE_1_31 \
  --support-unit kernel/ebpfos/task_views \
  --work BUILD/image --out RESULTS/image --jobs 4
```

`--import-refusals` is repeatable. Actual missing-extern load diagnostics
request additions. Also pass repeatable `--import-objects RESULTS/source/verified.json.gz`
to inspect all undefined function imports in the compiled ELF objects: libbpf
reports only the first missing extern, while later imports need the same image
rebuild. This option considers only existing catalogued functions, excludes
already declared imports and retains the actual `llvm-nm` outputs. An unreadable
compiled object fails preparation instead of reporting an empty import set.
Names marked as members of a source `--component-closure` cut remain
`component_body_required`; their missing compiled bodies cannot become native
forwarders through this selector.
All existing declarations and the selected declaration's
argument/context metadata remain. `imports/refusals.csv` reports missing or
ambiguous checked declarations, unavailable native providers and already
declared imports. No prototype or provider is invented. The selected list is
`imports/native-set.def`; use it when rerunning the scoped source cut. Each
compiled candidate still receives ordinary current-image verification and the
named linker's entry/context checks.
Quoted compiler-catalog identifiers and flag expressions are serialized as C
tokens for the kernel's token-pasting macros. Annotation string literals stay
quoted; their values and all selected flags remain unchanged.
When resuming native objects while the previous image is still an active input,
set `--resume --image-output BUILD/image-next`. The destination must be fresh;
the builder preserves the old image and reports the new boot-image path in
`ready.json.gz`.

After a caller-task plan finishes, extract the same named receipt format used
by the batch coverage reader:

```sh
python3 tools/rt.py report-task --run RESULTS/run --out DATA/live
```

The report checks settled link/unlink/rollback history and separate native
outputs. It joins removable observer counts to the actual selected workload
PIDs; counts from an unselected child do not establish an in-place function.
Per-function equivalence and per-call cost remain unmeasured unless the run
contains separate evidence for them.

Task-view selection belongs to the calling Linux task (TID). A cooperative
thread pool initializes a fresh owner in each selecting thread; changing one
thread does not switch its existing siblings. The common task report retains
individual TID counters and resolves ownership through the observer's TGID-keyed
process ancestry. It still requires that session's actual exec receipt and
offered versions; a known TID cannot supply missing process ancestry.
[Threaded SQLite execution and native sibling control](../../../experiments/rt-live/sqlite-threads-20261019-01-analysis.md).

After an unacknowledged cooperative begin, rollback or close, use
`rt_cooperative_recover(&views, MANAGER_PATH)` at the same calling task's idle
boundary. It loads a fresh ordinary task manager and retries restoration of the
pre-trial view. Failed manager preparation or restoration preserves the pending
owner and both graph leases. Success replaces the unusable manager and leaves
the owner reusable; normal close then restores native. Application batches pause
until recovery succeeds. Cold manager loading may issue ordinary syscalls, so
both leased versions must remain compatible with that transport work. Recovery
changes code selection and preserves completed effects; it does not undo data.
[KVM recovery with live SQLite objects](../../../experiments/rt-live/cooperative-recovery-20261019-01-analysis.md).

This is the common entry point for global batches and caller-task versions.
`source --through run` hands switching to this same `tools/rt.py batch` entry.
Its `--memory-mib` setting also applies to both runtime guests (default4096),
matching source admission. The named catalog retains earlier compiler and
verifier stops as refusals. `--from-phase run` can resume retained triples
without reopening compiler inputs;every offered object still gets its live
current-image load. The final `runtime.linked_here` count comes from checked
runtime acknowledgements,with per-call costs left unmeasured.
For a retained original-source list, use `python3 tools/rt.py source --help`;
the same command also accepts a plain newline-separated name list:

```sh
python3 tools/rt.py source --functions-file FUNCTIONS.txt --native-build LINUX_BUILD \
  --source-tree SOURCE_TREE --source-plugin COMPILER/source-boundaries.so \
  --compiler-tools COMPILER --runtime-tools ENTRY_TOOLS \
  --btf VMLINUX --image BZIMAGE --native-set DECLARED.def \
  --runtime-inputs INPUTS.json --scheduler-load APP \
  --background-workload experiments/rt-live/workloads/process-census.sh --through run \
  --work .build/RT/names --out results/RT-names
```

The experiments symbol owner and saved Kbuild recipe resolve each name's actual
C translation unit, including header-defined functions. Missing definitions,
missing recipes, ambiguous owners and unavailable selected sources retain
per-name intake refusals. Duplicate requested names select one function.
`named-source-manifest.json.gz` records the resolved list; later `--from-phase`
steps reuse it without reopening the native experiments or the name-list file.
This scans native symbol metadata, then compiles only the named cut. Entry,
execution-context and current-image verification checks remain unchanged.

Entry preparation also checks the emitted argument requirements against the
native declaration, using the same rules as L1's cold callable matcher.
`emitted_native_contract_argument_requirement_N` reports an additional requirement
on zero-based argument N, such as a scalar bound absent from the native
interface. A matching register layout does not discharge that requirement;
the function keeps its native binding.

A nonempty catalog whose functions all refuse still runs the shared command
service and reports each refusal. It publishes no entry; rollback returns
`-ENOENT` when no successful transition created history.

For missing external bodies in a scoped component, add
`--provider-refusals PRIOR/verified.json.gz` to the same named-source command
with `--component-closure`. Both `--functions-file` and explicit `--manifest`
inputs use it. It requests one finite wave of missing externs or native calls
rejected as “calling kernel function F is not allowed”
reported for the named callers, resolves their original configured C owners,
and runs the same compile, complete verification, checked provider join and
entry switch stages. The added names and callers are recorded in
`source-provider-requests.json.gz`. Missing source, ABI and verifier refusals
remain refusals; there is no recursive whole-image expansion or native fallback.

For a functional component, add `source --component-closure`. The source
importer prepares the configured TU, then `units --direct-call-closure`
keeps each selected root and its actual direct callees. The same source-aware
extractor retains original C prototypes on remaining callback declarations;
unavailable externs gain no invented source contract. After independent load
verification, the shared pipeline resolves imports to completely admitted
providers from the same named cut and current image. The existing C++
`compiled-imports --replace-native --link` tool checks source and physical ABIs
and joins their real bodies. The normal load driver and verifier check every
joined graph, with the original caller/provider field owners retained. Newly
admitted providers can resolve the next round of imports before one shared
entry switch. Failed attempts retain their diagnostics and an already admitted
caller keeps its previous version. No per-function adapter or native stub is
created. `independent-verified.json.gz` preserves the separate own-body results;
`providers/ROUND/` records actual joins and complete-graph verdicts. Imports
without an eligible compiled provider still need a registered native boundary.
Indirect target sets and complete unit selection remain obligations. The default
source mode retains the existing independent original-body scope.

For refused C members of that cut, the component path also tries one finite
source-provider wave. `source-providers/` records typed joins of the selected
original C units before BPF lowering, using `compiled-imports --source-closure`.
Only newly imported function definitions become local implementations of that
graph; caller exports and shared data linkage remain intact. Their actual source inlining attributes
are retained so a caller's concrete callback can become visible to ordinary
optimization. The existing source/physical ABI comparer checks these joins;
unknown imports and ambiguous providers still refuse. These source providers
have no admission credit on their own: every composed graph runs the full
compiler, field-authority extraction and complete load verifier. Existing
admitted members are left alone, failed compilations keep the prior product,
and new complete-graph failures remain in the attempt receipts. No native
registration or call permission is added by source composition.

The source-interface comparer treats DWARF signed/unsigned character encodings
as the corresponding integral encoding used by BTF reconstruction, while
retaining width, signedness, layout, annotations and calling-convention checks.
The source frontend also retains original C declaration types for called,
prototyped fixed-signature imports, as it does for variadic imports. This
preserves flexible-array source evidence before native boundary adaptation;
it does not equate unknown array bounds with zero-length arrays. Tagged
declarations remain outside this witness mechanism, and every joined body
still requires a complete load check.
A source-type match alone is not admission. For a previously refused caller,
a joined graph's actual verifier failure becomes its reported current stop;
a speculative failed join still cannot displace an admitted caller.

For controlled process inheritance, a `run` plan may set
`"launch_prefix": ["/fixture", "launch"]`. Both native and compiled launcher
scripts run through that same argv prefix. This permits a fixture to initialize
shared state once before the named sessions fork; it does not alter selection
or the ordinary call path. Optional count observers may export an `object_ids`
map with `rt_pid_count_key` keys and u64 values. The shared observer reader
writes `object-identities.csv`, treating the key's `reserved` word as a diagnostic
tag; identities grant no authority or lifetime capability.

For retained LLVM manifests,
the [source pipeline](../../../runtime/SOURCE.md) compiles, verifies, prepares and
links through this same named service. If retained prototypes or headers predate
the execution image, replay the configured unmodified C with `--source-tree`
rather than bypassing the entry layout checks. The [complete layout refusal
classes](../rt-live/entry-classes-20261018-02-analysis.md) use this same command
and report every name, including earlier compiler/admission stops. Retained bitcode with image-local
bindings takes `--source-btf ORIGINAL_VMLINUX` alongside the execution
`--btf VMLINUX`, so the existing typed image linker resolves them before
lowering. The [file/pipe cohort](../../../experiments/rt-live/file-arrivals-analysis.md) exercises
this path and retains every admission and entry refusal.
`source --native-inline-ir FILE.bc` supplies retained real inline definitions
to both lowering and entry preparation. The default also searches the retained
compiler inputs and image build;missing definitions remain ordinary failures.
The command compiles no function-specific adapter in Python: `compile` (alias
`prepare`) delegates to the existing `ondemand_prepare.py` compiler for an
explicit retained-source manifest; `build` delegates to `entry_build.py`;
`run` loads and verifies each offered object against the running image before
cold linking, executes the declared workload, then checks its outputs against
a separate native boot. Each stage accepts `--help`. For example:

```sh
python3 tools/rt.py compile --help
python3 tools/rt.py build --help
python3 tools/rt.py batch --snapshot FUNCTIONS.json --build-inputs INPUTS.json \
  --scheduler-load APP --workload WORKLOAD --native-image BZIMAGE --image BZIMAGE \
  --work .build/RT/batch --out results/RT-batch --retire-staging
```

Verified offer lists enter through `python3 tools/rt.py intake --help`; it
materializes every named source and preserves its writer authority and source
BTF contract. `compile` prepares those offers; `batch` loads/verifies and
links every emitted entry. No module/site filter is implicit. Use
`python3 tools/rt.py report-batch --help` to extract checked named receipts,
a refusal for every offered name, and the deduplicated headline against a
baseline `{"baseline":[{"function":"existing_name"}]}`. Repeated
`--previous-linked FUNCTIONS.csv` includes earlier batches. The
[1,453-offer gap](../../../experiments/rt-live/gap-analysis.md) uses this entry point throughout.
Probe-free batches leave calls and per-call costs unmeasured.
Named `batch` runs its independent native and compiled guests concurrently
by default (`--guest-jobs 2`, each4 vCPUs/2GiB). `run` accepts the same option
for global/task plans. `--guest-jobs 1` serializes the boots for comparison or
resource isolation. Both arms must finish before differential readback; a
failure retains both terminal outcomes and earns no checked throughput.
`report-batch` writes `throughput.csv`: the guest staging/boot/execution/export
wall interval excludes compilation and preparation, and repeated linked
activations are reported separately from unique new links per hour. This is
batch throughput,not per-call cost. The named service already offers all
emitted names at one request; `--batch-size` controls only the legacy transport.
Every object's live admission,entry/context checks and rollback checks remain;
the common whole-workload differential runs at each switch point rather than
starting a separate guest per function. Unobserved individual function
differentials remain unmeasured.
For traffic that continues during the switch itself, add
`batch --background-workload SCRIPT.sh`. The same shell workload starts on CPU1
in each separate native/compiled guest before the foreground sequence. It must
finish when `/tmp/rt-background-stop` appears; the launcher waits for it and
requires its exported `background.rc` to be zero before accepting the run.
Its own output remains in `background.log` alongside any application check
tables. This adds no ordinary-call routing operation. The foreground native
comparisons, per-entry quiescence and rollback checks still run normally.
For process/CPU flag-state traffic, build
`gcc -O2 -static experiments/rt-live/workloads/process-tsc.c -o BUILD/process-tsc`,
then use `--background-workload experiments/rt-live/workloads/process-tsc.sh`
and `--workload-file BUILD/process-tsc` with the same `source` or `batch`
command. Two processes share CPU1: one toggles `PR_SET_TSC`, while the other
keeps timestamp access enabled. They check task flags and actual instruction
faults across context switches. Timestamp values are discarded; this workload
collects no timing spans. An unexpected fault or failed state check rejects
the run through the common background-workload status check.
Reports parse verifier diagnostics for actual admission refusals;later native
entry/link refusals retain their acknowledged stage,reason and errno. A
successful candidate verifier log is not a link-failure explanation. Source
admission and replacement admission can use different program contexts; every
replacement is reloaded in its actual context. A KOperation registration error
can mean that an existing descriptor is excluded in that context. Resolve its
BTF ID against the execution image before calling it a missing instruction.
Cold ABI diagnostics retain native/compiled type chains. Fixed byte views accept
only bounded scalar-only native storage; opaque pointers do not establish a
stronger typed-pointer contract.

`batch` defaults to the named service. One snapshot performs link-all, unlink,
and two rollbacks. Multiple `--snapshot` arguments offer new/changed candidates
from each successive snapshot through the same resident service, then unlink,
restore, and unlink the accumulated selection. Every switch point runs a native
differential. `--interface batch` remains only for legacy transport receipts. `experiments/rt-live/ondemand_run.py` and `component_run.py` are
compatibility wrappers; owned KVM transport is in `runtime/link/pipeline.py`, batch
orchestration in `runtime/link/batch.py`, and cold adapters in `runtime/link/host/`.
The older per-process loader uses the same `rt_function_candidate` operation.

A plan names `image`, a `files` mapping of guest basenames to host artifacts,
`controller`, `manager`, `task_manager`, `native` (a native workload shell
script), `sessions`, and `compare` pairs. Paths are relative to the plan.
An example is [named-plan.example.json](../../../experiments/rt-component-runtime/named-plan.example.json). Each session
has a flat candidate `catalog`, a JSON-lines `commands` file, and `scope`
(`global` or `task`). Catalog rows contain `function`, `status: "emitted"`,
`object`, `fields`, and optional `module`/`site` metadata. Artifact paths are
relative to the catalog; archived guest-root paths are also accepted. The
live load and L1 checks, rather than the row's label, determine eligibility.
Task sessions can use different catalogs for different versions of the same
names. Sessions run concurrently in one compiled guest.

Commands use the same protocol for both scopes:

```json
{"op":"link","functions":["__x64_sys_mmap","__x64_sys_munmap"]}
{"op":"exec","argv":["/application"],"stdout":"/output/application.csv"}
{"op":"unlink","functions":["__x64_sys_mmap"]}
{"op":"rollback"}
{"op":"status"}
```

A link request can offer a new catalog at its switch point:

```json
{"op":"link","functions":["__x64_sys_mmap"],"catalog":"next-functions.json"}
```

For `run`, catalog paths are relative to the host command file, and candidate
paths are relative to that catalog. The shared transport stages both catalogs
and artifacts. The raw guest protocol takes guest paths. Missing catalog
requests retain their live refusal replies. In task scope, an explicit catalog
loads/verifies fresh candidates and replaces selected bindings in one immutable
view. Rollback retains and restores the previous view and binding indices;
failed offers leave it selected. `bindings` reports session-local candidate
indices, not a verification credential. Without a catalog, a link uses the
startup offers and keeps already selected bindings.

Global scope also replaces resident names from an explicit catalog. Each
new candidate undergoes the same current-image load and complete L1 entry
checks. An active journal stages its inactive generation and switches the
direct target. After unlink, a cold inactive journal binds the requested version
from native, without briefly activating an old version to prepare it. Logical
version leases survive reuse of the two physical slots, so deep rollback can
restage earlier versions. Status `bindings` reports both logical `candidate`
and diagnostic `physical` slot; those numbers need not agree. This uses the
existing L1 prepare/switch operations and adds nothing to ordinary calls.
[Global version evidence](../../../experiments/rt-live/global-refresh-analysis.md) supersedes the
earlier explicit resident-refresh refusal in the
[catalog checkpoint](../../../experiments/rt-live/named-refresh-analysis.md). No application
effects are inverted by a code-only rollback.

For a deliberate negative case, batch commands may declare `expect_errno`
(default0). The reader requires that exact reply, successful recovery and no
pending transaction; a refused command cannot report applied changes. History
is checked by logical bindings, including same-name changes, rather than only
by active names. Physical slots may differ after restoring an old version.

For a complete component, set `"require_all": true` on `link`, `link_all`
or `unlink`. The service prepares and checks every requested member first. If
any refuses, it returns `-ECANCELED` (`-125`), reports every original refusal,
and leaves all bindings and rollback history unchanged. Eligible changes report
`component_incomplete`, preserving the last completed preparation stage. Prepared code may remain resident for a
later retry; no eligible member is published by the refused request. The shared
reader also rejects successful partial selections in this mode. This checks
selection completeness, not cross-version state invariants or atomic visibility
of independent global entry journals. A component with unresolved members is
not a completed replacement.

```json
{"op":"link","functions":["component_read","component_write"],"require_all":true}
```

`link_all` offers the catalog. Requests check the actual current-image verifier
load, native entry and allowed execution context. Replies give each offered
name's raw errno, stage, refusal reason and applied state. Eligible names may
proceed alongside refused names. `rollback` reverses the last successful
state-changing request; a failed switch retains recovery state and blocks
further mutations/workload execution until recovery. EOF restores this
session's native selection. Code rollback does not undo application effects.

A task session selects the **calling controller task**, and `exec` children
inherit its immutable syscall view. It cannot select arbitrary remote PIDs,
workers or IRQ contexts. Task composition publishes one complete immutable
view (currently at most32 exports); global selection retains independent
per-function L1 journals and visibility points, not an atomic multi-entry
switch. Existing L1 checks, code leases and switch semantics remain intact.
Child draining occurs outside ordinary calls. This port adds no call-path
operation; it establishes no zero-cost or universal compatibility claim.

Declare per-command expectations with session `expect` entries (`errno`,
`active_count`, etc.) and workload byte comparisons with `compare`.
`table_checks` checks explicit CSV columns; `compare_tables` compares declared
columns and explicitly excluded control kinds. Missing data or differences
fail. Both `run` and `batch` use the shared logical transaction reader. New
`run` receipts retain each staged request list and check all replies, rollback
versions and child drain, independently of optional plan expectations.
`check --plan PLAN --out RAW` rechecks exported requests/results without another
boot or surviving build tree. Older receipts lacking requests cannot establish
this automatic history check. Task pending steps must declare `expect_recovery_pending:true` (or a session
expectation `recovery_pending:true`) and the expected errno. While pending,
`selection_known:false` marks bindings as the last acknowledged logical map;
workload execution and mutations refuse EOWNERDEAD. The first healthy
`rollback` recovers the failed attempt and reports `recovered_pending:true`,
preserving successful history. A subsequent `rollback` undoes that successful
transaction. The complete run must end recovered; global pending-history
receipts remain unsupported by the automatic reader.

For task-scope selection diagnostics, link/unlink/rollback requests may set
`selection_transport:"frozen"` or `"write-only"`. They load the unchanged
manager with a frozen request map (real update EPERM before dispatch) or a
user-write-only map (reply lookup EPERM after dispatch). Verification and
composition still use the healthy manager; ordinary component calls gain no
operation. Remove the option for healthy recovery. For example:

```json
{"op":"rollback","selection_transport":"write-only","expect_errno":-1,"expect_recovery_pending":true}
{"op":"rollback"}
{"op":"rollback"}
```

[Shared reader evidence](../../../experiments/rt-live/shared-readback-analysis.md) and
[pending task evidence](../../../experiments/rt-live/pending-interface-analysis.md). These are bounded differentials, not proofs for every argument. A plan
with no declared comparisons earns no differential credit.

Optional `RT_LINK_COUNT_PLAN`/`RT_LINK_COUNT_OBJECT` in a session's
`environment` attach existing removable counters; the plan needs `function`,
`slot`, `result_bits` and `scalar_differential` for each sample. Counter outputs
are separate per session. Multiple loaded copies of one compiled name share
an aggregate counter, reported once per slot (not once per attachment). These
counts include cold controller calls if its selected view uses that function.
No new timing study is enabled by default; unsampled
costs remain unavailable. [Framework-port evidence](../../../experiments/rt-live/framework-port-analysis.md)
records the global and task migrations, initial failures and remaining gaps.

# Component runtime workstream

The first component is Linux's windowed min/max tracker:
`minmax_running_min`, `minmax_running_max`, and `minmax_subwin_update`.
The two public functions are Linux exports. They maintain the three samples
in `struct minmax`; the private helper advances the time windows.

All three are closure-complete in WK `20261011T235356Z`. This group has
state that survives calls, bounded scalar updates, and no allocation,
pointer topology, waits, or registration dependencies. Linux TCP and RxRPC
call these exports. Those callers are absent from the NET-disabled canonical
configuration; this first test exercises the unchanged functions from a
compiled test entry, rather than claiming admission of those callers.
FIFO mutation/allocation and list/tree mutation are still incomplete in
WK, so they would make this workstream depend on remaining compiler work.

Step 1 is measured in [the selection analysis](../../../experiments/rt-component-runtime/selection-analysis.md) and
[CSV](../../../experiments/rt-component-runtime/selection.csv): 32,768 separate-native/compiled calls, with complete
state snapshots after every update. The source bodies are selected from the
canonical IR by the project's C++ component linker and lowered using the
retained WK passes. The controller uses libbpf only for the test bootstrap
and observation. It is not an OS runtime.

Reproduce from the repository root:

```sh
python3 experiments/rt-component-runtime/run_minmax.py --out results/rt-minmax-NEW
```

`--compiler-run` selects a retained WK compiler; `--kernel-build` selects
the L1 image and descriptor BTF. Canonical IR, BTF and images are read in
place. All raw outputs are compressed. Python only orchestrates and reports;
the fixture is C and the loader/controller is C++ using libbpf's C API.

Next are compiled loading/linking, whole-call switching, registration
inverses, and joint layout migration/rollback, in that order. The old
pthread model under `runtime/` is not their implementation. The
[frozen obligations](../../history/idioms/component-switching.md) still apply;
per-process views remain deferred.

Step 2 now has an admitted publication-time contract scan in
`runtime/link/compiled/link.c`, and a C++ libbpf-backed serializer using the
existing BTF model. [Analysis](../../../experiments/rt-component-runtime/link-analysis.md), [attempts](../../../experiments/rt-component-runtime/link-attempts.csv)
and [state snapshots](../../../experiments/rt-component-runtime/link-cases.csv) record 104 final native/compiled cases
and the corrected incomplete-registry counterexample. This is a prepared
part of linking, not complete operational loading or direct-call binding.

```sh
python3 experiments/rt-component-runtime/run_link.py --out results/rt-link-NEW
```

The next [loading measurement](../../../experiments/rt-component-runtime/loaded-analysis.md), with [CSV](../../../experiments/rt-component-runtime/loaded.csv),
loads one min/max object with two direct-call entries sharing live state,
resolves actual resident global subprograms with the compiled policy, and
matches 16,384 calls against original Linux exports in a separate guest.
Cross-object call patching and concurrent switching remain open.

```sh
python3 experiments/rt-component-runtime/run_loaded.py --out results/rt-loaded-NEW
```

The runners accept the retained WK run directory or its `.tar.gz` archive;
only the selected compiler tools are restored from that archive.

The [direct-call publication measurement](../../../experiments/rt-component-runtime/direct-analysis.md), with
[CSV](../../../experiments/rt-component-runtime/direct.csv), separately compiles the provider and a caller, matches
imports by symbol, BTF prototype and interface layout version, and uses
libbpf's standard static ELF linker. The linked caller's complete closure
is admitted and compared with the original Linux exports in separate KVM
guests. Reordered layouts and duplicate exports refuse before publication;
the unresolved caller fails without any native fallback. This bootstrap
composition carries provider bodies into caller closures. It does not yet
switch independently allocated code, measure quiescence or migrate state.

```sh
python3 experiments/rt-component-runtime/run_direct.py --out results/rt-direct-NEW
```

The next [drain inspection measurement](../../../experiments/rt-component-runtime/drain-analysis.md), with
[key CSV](../../../experiments/rt-component-runtime/drain.csv) and [complete snapshots](../../../experiments/rt-component-runtime/drain-cases.csv), compiles
`runtime/link/compiled/drain.c` through the project pipeline. It refuses old-code
execution holders, suspended returns, pending entries, incomplete inventories
and changed snapshots off the ordinary call path. Separate native/compiled
KVM guests match 69 cases, 352 snapshots and 138 original Linux min/max calls.
Execution records are explicit test inputs; frame discovery, admission
closure and an actual concurrent version switch remain open.

```sh
python3 experiments/rt-component-runtime/run_drain.py --out results/rt-drain-NEW
python3 experiments/rt-component-runtime/extract_drain.py --run results/rt-drain-NEW
```

The [boundary producer measurement](../../../experiments/rt-component-runtime/boundary-analysis.md), with
[key CSV](../../../experiments/rt-component-runtime/boundary.csv), [all records/state](../../../experiments/rt-component-runtime/boundary-cases.csv) and
[test drain timings](../../../experiments/rt-component-runtime/boundary-timings.csv), adds compiled C execution-record
production. Three actual BPF task entries stay in flight while the compiled
scanner sees their records; joining each leaves three→two→one→zero blockers.
Separate native/compiled KVM guests match 8 trials, 117 snapshots and 48
original Linux min calls. The output-alias counterexample is corrected by
scalar-return APIs. This is task-entry production, not all-context frame
discovery or a second-version publication.

```sh
python3 experiments/rt-component-runtime/run_boundary.py --out results/rt-boundary-NEW
python3 experiments/rt-component-runtime/extract_boundary.py --run results/rt-boundary-NEW
```

The [admission closure measurement](../../../experiments/rt-component-runtime/admission-analysis.md), with
[key CSV](../../../experiments/rt-component-runtime/admission.csv), [complete observations](../../../experiments/rt-component-runtime/admission-cases.csv) and
[boundary timings](../../../experiments/rt-component-runtime/admission-timings.csv), reserves entries and selects their
binding under one compiled writer. Two held calls drain while admission stays
closed; a delayed prelude and late entries refuse without touching source
state. Abort reopens the original binding and a retained request completes.
Separate KVM guests match 240 observations, 520 denials and 48 source calls.
The fresh unused-slot counterexample is fixed; existing drain and boundary
regressions pass. This supplies entry closure for this fixture, with actual
second-version publication and complete scheduling integration still open.

The original WK experiments has been removed; the same compiler and small selected
IR survive in RT's compressed artifacts. Reproduce without restoring a whole
run or copying canonical inputs:

```sh
python3 experiments/rt-component-runtime/run_boundary.py --admission \
  --compiler-run results/rt-boundary-records-20261012-01 \
  --source-run results/rt-boundary-records-20261012-06 --out results/rt-admission-NEW
```

`extract_admission.py` takes that `--run`, plus the existing boundary runner's
`--regression` and drain runner's `--drain-regression` output directories.

The [resident-graph publication measurement](../../../experiments/rt-component-runtime/switch-analysis.md), with
[key CSV](../../../experiments/rt-component-runtime/switch.csv), [all state](../../../experiments/rt-component-runtime/switch-cases.csv), [publication timings](../../../experiments/rt-component-runtime/switch-timings.csv)
and [ordinary-call batches](../../../experiments/rt-component-runtime/switch-ordinary.csv), adds compiled publication
after closed, generation-stable drain. Two provider versions are emitted
separately, checked against the original Linux BTF and typed-linked into
admitted caller graphs. Eight publications match 384 native/compiled snapshots
and 80 min/max calls on the same live objects. Busy and stale-zero publications
refuse. A further 2,097,152 direct calls per guest compare one shared loop from
raw and boundary-managed entries. Both versions remain resident; independent
code patching/loading, full scheduling integration and retirement remain open.

```sh
python3 experiments/rt-component-runtime/run_switch.py --out results/rt-switch-NEW
python3 experiments/rt-component-runtime/extract_switch.py --run results/rt-switch-NEW
```

The [export-journal measurement](../../../experiments/rt-component-runtime/effects-analysis.md), with [key CSV](../../../experiments/rt-component-runtime/effects.csv),
[source/entry observations](../../../experiments/rt-component-runtime/effects-cases.csv) and [all journal records](../../../experiments/rt-component-runtime/effects-journals.csv),
adds compiled recording, rebinding, partial abort and removal of the runtime's
two min/max export registrations. Separate KVM guests match 552 observations,
2,992 journal observations, 16 aborts (eight partial reversals), eight
superseded removals and one current removal, preserving completed source work.
The existing publication differential passes again. Min/max has no source
callback/timer/work/ops registrations; their paired-idiom ledger coverage and
layout migration remain open. Registration removal does not retire code.

```sh
python3 experiments/rt-component-runtime/run_switch.py --effects --out results/rt-effects-NEW
python3 experiments/rt-component-runtime/run_switch.py --out results/rt-effects-regression-NEW
python3 experiments/rt-component-runtime/extract_switch.py --effects --run results/rt-effects-NEW \
  --regression results/rt-effects-regression-NEW
```

The [live layout measurement](../../../experiments/rt-component-runtime/layout-analysis.md), with [key CSV](../../../experiments/rt-component-runtime/layout.csv),
[object state](../../../experiments/rt-component-runtime/layout-cases.csv) and [complete storage](../../../experiments/rt-component-runtime/layout-storage.csv),
changes the owned min/max type from 24 to 32 bytes. C++ LLVM/BTF tools evolve
the source type and generate typed C migration and a checked inverse. The
compiled runtime quiesces known users and publishes all three migrated objects
and both exports in one epoch. Separate KVM guests match eight publications,
97 complete observations and 112 source calls, with 16 copy/publication aborts
and four inverse refusals preserving current active state. A stale layout
caller refuses typed linking. Both code/storage allocations remain resident;
general object/reference discovery and retirement remain open.

```sh
python3 experiments/rt-component-runtime/run_layout.py --out results/rt-layout-NEW
python3 experiments/rt-component-runtime/extract_layout.py --run results/rt-layout-NEW
```


The [cancellation measurement](../../../experiments/rt-component-runtime/cancellation-analysis.md), with
[key data](../../../experiments/rt-component-runtime/cancellation.csv), [object state](../../../experiments/rt-component-runtime/cancellation-cases.csv),
[complete storage](../../../experiments/rt-component-runtime/cancellation-storage.csv) and [timings](../../../experiments/rt-component-runtime/cancellation-timings.csv),
fixes abort after a returned partial export change. The previous runtime reopened
an old graph with one candidate export in both KVM guests. Cancellation now
reverses the ledger before releasing the writer. An unavailable inverse retains
exclusion until repair/retry. Eight cancellations, eight publication validation
aborts, eight later publications and 112 original Linux calls match native;
the preceding full layout differential also passes. The owner supplies the
transaction's exact ledger; general owner-death recovery remains open.

```sh
python3 experiments/rt-component-runtime/run_layout.py --recovery fixed --out results/rt-cancellation-NEW
python3 experiments/rt-component-runtime/run_layout.py --out results/rt-cancellation-regression-NEW
python3 experiments/rt-component-runtime/extract_cancellation.py \
  --counterexample results/rt-migration-cancellation-20261012-01 \
  --run results/rt-cancellation-NEW --regression results/rt-cancellation-regression-NEW
```

The counterexample used the previous runtime and is retained with its actual
inputs in the first run. `--recovery counterexample` describes that historical
expectation; it should fail against the repaired runtime.


The [moved-field layout measurement](../../../experiments/rt-component-runtime/prefix-analysis.md) adds a BTF-derived
prefix layout: the live sample array moves eight bytes and every one of its
37 original Linux loads/stores is recompiled. Actual callers, array storage,
migration and both exports publish in one epoch. A separate native oracle calls
the unmodified Linux algorithm on its original record. Eight publications and
112 calls match with copy/export/inverse failures; eight cancellation trials
also match, and the tail-layout regression passes. [Key data](../../../experiments/rt-component-runtime/prefix.csv) and
[address mappings](../../../experiments/rt-component-runtime/prefix-addresses.csv) record the physical change. General
reference rebasing, object discovery and retirement remain open.

```sh
python3 experiments/rt-component-runtime/run_layout.py --prefix-layout --out results/rt-prefix-NEW
python3 experiments/rt-component-runtime/run_layout.py --prefix-layout --recovery fixed --out results/rt-prefix-recovery-NEW
python3 experiments/rt-component-runtime/run_layout.py --out results/rt-prefix-regression-NEW
python3 experiments/rt-component-runtime/extract_relayout.py --run results/rt-prefix-NEW \
  --recovery results/rt-prefix-recovery-NEW --regression results/rt-prefix-regression-NEW
```


The [packed-field measurement](../../../experiments/rt-component-runtime/packed-analysis.md) swaps each sample's timestamp
and value. BTF source compilation updates the helper's sample argument and two
local temporaries as well as the parent objects. All 51 original memory widths
remain; 29 packed accesses convert their register representation. Typed migration
transfers six named integer leaves. Eight publications and 112 Linux calls match
an unmodified separate-native reference; cancellation and both earlier layouts
also pass. [Key data](../../../experiments/rt-component-runtime/packed.csv) and [access mappings](../../../experiments/rt-component-runtime/packed-accesses.csv) record
the change. General reference/producer discovery and retirement remain open.

```sh
python3 experiments/rt-component-runtime/run_layout.py --reorder-layout --out results/rt-packed-NEW
python3 experiments/rt-component-runtime/run_layout.py --reorder-layout --recovery fixed --out results/rt-packed-recovery-NEW
python3 experiments/rt-component-runtime/run_layout.py --prefix-layout --out results/rt-packed-prefix-regression-NEW
python3 experiments/rt-component-runtime/run_layout.py --out results/rt-packed-tail-regression-NEW
python3 experiments/rt-component-runtime/extract_packed.py --run results/rt-packed-NEW \
  --recovery results/rt-packed-recovery-NEW --prefix-regression results/rt-packed-prefix-regression-NEW \
  --tail-regression results/rt-packed-tail-regression-NEW
```


The [journal ownership measurement](../../../experiments/rt-component-runtime/owned-journal-analysis.md) makes the
migration domain retain its prepared journal and selected code/type graph.
Cancellation and publication cannot accept a different journal. The historical
counterexample reopens the old graph with one candidate export; the repaired
compiled runtime reverses that export even after another journal is prepared.
Eight trials also exercise unavailable inverses, repair/retry and later joint
publication. [Key data](../../../experiments/rt-component-runtime/owned-journal.csv) and [journal observations](../../../experiments/rt-component-runtime/owned-journal-transactions.csv)
retain the separate-native differential; general references and retirement remain open.

```sh
python3 experiments/rt-component-runtime/run_layout.py --reorder-layout \
  --recovery journal-fixed --out results/rt-owned-journal-NEW
python3 experiments/rt-component-runtime/run_layout.py --reorder-layout \
  --out results/rt-owned-journal-regression-NEW
python3 experiments/rt-component-runtime/extract_owned_journal.py \
  --counterexample results/rt-owned-journal-20261012-03 \
  --run results/rt-owned-journal-NEW --regression results/rt-owned-journal-regression-NEW
```

`journal-counterexample` expects the historical bug and should fail on the
repaired runtime. Its actual source and compiler inputs are retained in run 03.
The runner defaults now use the retained packed-reorder compiler and selected
IR because the earlier boundary/compiler directories were archived.


The [migration-runtime handover measurement](../../../experiments/rt-component-runtime/handover-analysis.md) replaces the
already admitted migration engine and its complete generated-migrator/caller
closure. Its cursor, journal and source objects remain live across the update.
Independent compiled entry/drain/link code accounts for held calls and explicit
saved migration continuations; both block replacement, and continuations finish
or cancel through their original graph while admission stays closed. New entries
reach the replacement graph. Eight publications, 81 complete observations and
104 Linux calls match in separate native/eBPF KVM guests. The runtime layouts
stay unchanged; other runtime dependencies and code retirement remain open.
[Key data](../../../experiments/rt-component-runtime/handover.csv) and [all storage](../../../experiments/rt-component-runtime/handover-storage.csv) retain the result.

```sh
python3 experiments/rt-component-runtime/run_layout.py --runtime-handover \
  --reorder-layout --out results/rt-handover-NEW
python3 experiments/rt-component-runtime/run_layout.py --reorder-layout \
  --global-import-controls --out results/rt-handover-regression-NEW
python3 experiments/rt-component-runtime/extract_handover.py \
  --run results/rt-handover-NEW --regression results/rt-handover-regression-NEW
```

The handover runner also checks real external-data ELF imports: a matching
record binds; an equal-size reordered record refuses before loading. Canonical
inputs remain in place and the two runtime variants use the same actual storage.


The [sample-growth measurement](../../../experiments/rt-component-runtime/growth-analysis.md) grows each sample's storage
and array stride to 16 bytes. Both Linux local sample allocations and their
lifetimes change with the parent; all 51 original memory widths remain. Six
retained fields migrate by BTF correspondence into a 56-byte parent. The normal
and cancellation histories compare complete storage against separate native
KVM using the original Linux algorithm. This closes these private construction
sites; arbitrary allocators and escaped references remain open.

```sh
python3 experiments/rt-component-runtime/run_layout.py --grow-samples --out results/rt-sample-growth-NEW
python3 experiments/rt-component-runtime/run_layout.py --grow-samples --recovery fixed --out results/rt-sample-growth-recovery-NEW
python3 experiments/rt-component-runtime/run_layout.py --reorder-layout --out results/rt-sample-growth-regression-NEW
python3 experiments/rt-component-runtime/extract_growth.py --run results/rt-sample-growth-NEW \
  --recovery results/rt-sample-growth-recovery-NEW --regression results/rt-sample-growth-regression-NEW
```

The [transaction-token measurement](../../../experiments/rt-component-runtime/tokens-analysis.md) saves a command from an
old migration, cancels it, then prepares the same candidate in a fresh epoch.
The old runtime accepted delayed cancellation and publication against that new
transaction. Both now require the saved begin token and refuse without changes;
matching-token progress still completes. The test uses the grown sample layout
and checks every normalized storage byte. It also reruns partial-export rollback,
unavailable inverses and replacement of the migration runtime itself.

```sh
python3 experiments/rt-component-runtime/run_layout.py --grow-samples --transaction-tokens fixed --out results/rt-token-NEW
python3 experiments/rt-component-runtime/run_layout.py --grow-samples --recovery journal-fixed --out results/rt-token-layout-NEW
python3 experiments/rt-component-runtime/run_layout.py --reorder-layout --runtime-handover --out results/rt-token-handover-NEW
python3 experiments/rt-component-runtime/extract_tokens.py --before results/rt-transaction-token-20261012-01 \
  --run results/rt-token-NEW --layout-regression results/rt-token-layout-NEW --handover-regression results/rt-token-handover-NEW
```

The before run retains its original runtime/fixture snapshots. The runner's
`counterexample` mode expects the old acceptance and diagnoses a failure if run
against the repaired runtime; it does not select an unsafe product implementation.

The [registration-reuse measurement](../../../experiments/rt-component-runtime/registrations-analysis.md) retains an old
committed export ledger, replaces min/max and publishes that same compiled
version again. Before repair, delayed removal deleted both fresh exports and
cleared their entry binding. Registration incarnations from the existing writer
now distinguish those publications. Held source calls drain before migration;
eight delayed removals preserve sixteen publications and 128 Linux calls.
Matching current removal still unregisters both entries while closed. Rollback
and migration-runtime handover run again against the expanded runtime records.

```sh
python3 experiments/rt-component-runtime/run_layout.py --grow-samples --registration-reuse fixed --out results/rt-registration-NEW
python3 experiments/rt-component-runtime/run_layout.py --grow-samples --recovery journal-fixed --out results/rt-registration-rollback-NEW
python3 experiments/rt-component-runtime/run_layout.py --reorder-layout --runtime-handover --out results/rt-registration-handover-NEW
python3 experiments/rt-component-runtime/extract_registrations.py --before results/rt-registration-reuse-20261012-01 \
  --pilot results/rt-registration-reuse-20261012-02 --run results/rt-registration-NEW \
  --rollback results/rt-registration-rollback-NEW --handover results/rt-registration-handover-NEW
```

The before run retains its original runtime/fixture snapshots; `counterexample`
mode expects the old loss and fails diagnostically against the repaired runtime.

The [reactivation measurement](../../../experiments/rt-component-runtime/reactivation-analysis.md) removes the current
min/max entries and publishes them again without reconstructing their live
objects. The earlier drain rejected the absent binding and prevented publication.
An explicit absent-domain scan now counts holders of every code version; an
explicit pending-record control, changed zero scan and partial export publication
all refuse before activation. Eight removals/reactivations preserve 80 original
Linux calls and every retained source byte. This uses the same admitted code
and compatible retained layout; loading independent new code remains open.

```sh
python3 experiments/rt-component-runtime/run_layout.py --grow-samples --reactivation fixed --out results/rt-reactivation-NEW
python3 experiments/rt-component-runtime/run_layout.py --grow-samples --recovery journal-fixed --out results/rt-reactivation-rollback-NEW
python3 experiments/rt-component-runtime/run_layout.py --reorder-layout --runtime-handover --out results/rt-reactivation-handover-NEW
python3 experiments/rt-component-runtime/extract_reactivation.py --before results/rt-reactivation-20261012-01 \
  --run results/rt-reactivation-NEW --rollback results/rt-reactivation-rollback-NEW --handover results/rt-reactivation-handover-NEW
```

The retained before run expects unavailable reactivation against the original
runtime. Its snapshots preserve that API; the repaired runtime has no mode
that selects the former behavior.

The next loading step follows the maintainer's [current native-set plan](../../history/2026-10-28-native-set.md).
The C++ ELF linker now leaves `.ksyms` function imports for libbpf/L1 while
binding ordinary component imports to compatible compiled bodies. The selected
Linux min/max provider and caller are separate BPF objects; the caller uses
Linux's registered numeric-iterator kfuncs to return the computed value.
[Analysis and CSVs](../../../experiments/rt-component-runtime/kfunc-analysis.md) retain the original linker refusal,
pointer-return ABI mismatch, optional-map-mapping ownership failure, preparation
errors and final separate-native/eBPF KVM comparison. All 16,384 complete source
observations match. Scalar prototypes, four-byte iterator storage, missing kfuncs,
missing compiled providers and conflicting definitions refuse. Shared-state
matching/reordered-layout controls pass. Native-set hub execution and its
dependent-function admission counts remain with WK.

```sh
python3 experiments/rt-component-runtime/run_kfunc.py --out results/rt-kfunc-link-NEW
python3 experiments/rt-component-runtime/extract_kfunc.py
```

The runner restores only the selected component and compiler tools, then builds
the ABI pass from committed `f24fac1f7` with its include tree. The extractor's
seven retained run paths document this particular comparison.

The first BusyBox-path component is now the original Linux `vm_stat_account`,
owning four mapping counters. [Analysis and CSVs](../../../experiments/rt-component-runtime/vm-analysis.md) record
128 BusyBox-generated requests, 288 source calls, eight resident-graph
publications and 176 matching observations in separate native/eBPF KVM guests.
Two calls park with live state; early publication and a late entry refuse,
then a fresh drain permits publication without mixing a completed segment's
versions. Actual BusyBox file work traces the selected native function.
The component objects are private: live kernel syscall routing is still
native, and this does not count toward an 80% replacement claim.

```sh
python3 experiments/rt-component-runtime/run_vm.py --out results/rt-busybox-vm-NEW
python3 experiments/rt-component-runtime/extract_vm.py --run results/rt-busybox-vm-NEW
```

The C++ compiled-import tool checks the original source prototype before
adopting its provider's physical BPF declaration. Kernel imports retain their
kernel prototypes. Source/header, BTF-name, callback-bounds and observation
failures are retained; the final kernel and verifier budgets stay unchanged.

The accounting component also exercises the compiled export ledger with
BusyBox-generated requests. [Analysis and CSVs](../../../experiments/rt-component-runtime/vm-effects-analysis.md) compare
source state and both export records across partial publication rollback,
superseded removal, damaged-current removal refusal, and current removal and
reactivation. These are runtime descriptors for the two directly bound source
call sites; the Linux function registers no callbacks or queued work. The
private-object and live-routing limits above still apply.

```sh
python3 experiments/rt-component-runtime/run_vm.py --effects --out results/rt-busybox-effects-NEW
python3 experiments/rt-component-runtime/extract_vm_effects.py --run results/rt-busybox-effects-NEW
```

The next accounting step retains accepted scalar requests while entries are
closed. [Analysis and CSVs](../../../experiments/rt-component-runtime/vm-arrivals-analysis.md) record 24 accepted/delivered
operations, 336 source calls, 208 source states, 196 operation states and 65
export states matching separate native/eBPF KVM. Occupied records, duplicate
delivery, changed publication scans and old completion tokens refuse without
losing their current operation. Eight new-version operations park in flight;
seven delayed completions from previous uses leave them executing. Live kernel
routing and general continuation/context integration remain open.

```sh
python3 experiments/rt-component-runtime/run_vm.py --arrivals --out results/rt-busybox-arrivals-NEW
python3 experiments/rt-component-runtime/extract_vm_arrivals.py --run results/rt-busybox-arrivals-NEW
```

Accepted-operation dispatch now carries its original acceptance token and
atomically claims the operation with its bound pending entry reservation.
[Analysis and CSVs](../../../experiments/rt-component-runtime/vm-dispatch-analysis.md) retain seven delayed entries that
previously consumed new operations at recycled record indices, the repaired
refusals with operation/slot/source counts unchanged, and the existing arrival
regression. Bound dispatch is the default for `--arrivals`; `--dispatch
counterexample` explicitly selects the former behavior for the fault test.
Compact worker logging recovers a saturated verbose load without changing
the BPF object or verifier budget. Kernel routing remains outside this test.

```sh
python3 experiments/rt-component-runtime/run_vm.py --dispatch fixed --out results/rt-busybox-dispatch-NEW
```

The next BusyBox member is Linux's per-CPU allocator hint updater,
`pcpu_block_update`. [Analysis and CSVs](../../../experiments/rt-component-runtime/pcpu-analysis.md) record typed component
linking, a 32-to-40-byte owned record change, concurrent old users, generated
migration, copy/publication rollback and checked migration back. Separate
native/eBPF KVM matches 368 source calls and eight publications under 128
acknowledged BusyBox mount/file workloads. Actual kernel calls are traced
separately; the compiled component owns three private records. Live BusyBox
replacement remains zero. No new KOperations or whole-image run.

```sh
python3 experiments/rt-component-runtime/run_pcpu.py --out results/rt-busybox-pcpu-NEW
python3 experiments/rt-component-runtime/rerun_pcpu.py --from-run results/rt-busybox-pcpu-NEW --out results/rt-busybox-pcpu-REPEAT
```

[Accepted allocator work across layout changes](../../../experiments/rt-component-runtime/pcpu-arrivals-analysis.md)
adds the existing compiled arrival protocol to this graph. All 152 accepted
operations complete once across migration and rollback; 128 delayed entries
and 128 delayed completions refuse after record reuse. Both source providers
remain byte-identical to the earlier layout test. Separate native/eBPF KVM
matches all source, input and journal state. Live replacement remains zero.

```sh
python3 experiments/rt-component-runtime/run_pcpu.py --arrivals --out results/rt-pcpu-arrivals-NEW
python3 experiments/rt-component-runtime/rerun_pcpu.py --arrivals --from-run results/rt-pcpu-arrivals-NEW --out results/rt-pcpu-arrivals-REPEAT
```

[Compiled component loading and descriptor release](../../../experiments/rt-component-runtime/load-analysis.md) adds
product C that invokes the stock program-load and close helpers. The compiled
loader creates eight independent allocator programs; their 128 source calls
match separate native KVM. Bad BTF descriptors and bad userspace log addresses
refuse while preserving the previous reference. ELF/BTF preparation remains
bootstrap work; integration with concurrent publication and live BusyBox
objects remains open.

```sh
python3 experiments/rt-component-runtime/run_load.py --out results/rt-compiled-load-NEW
```

[Loaded references through quiescence](../../../experiments/rt-component-runtime/reference-analysis.md) connects compiled
loading to the compiled entry publisher and descriptor retirement. Old allocator
syscalls remain in flight during replacement loading; publication waits for
their complete drain. Nine loads, eight publications and 272 Linux source calls
match separate native KVM, with one retained private owned record. Delayed release
commands refuse after numeric descriptor reuse. Live BusyBox routing remains open.

```sh
python3 experiments/rt-component-runtime/run_load.py --references --out results/rt-program-references-NEW
```

[Loaded references with registration journals](../../../experiments/rt-component-runtime/loaded-effects-analysis.md)
couples actual descriptors to compiled effect publication, rollback and removal.
Separate native/eBPF KVM matches nine loads, eight publications and 272 source
calls, with eight partial-publication rollbacks and a removal inverse refusal
that retains the descriptor and closed entry until repair and fresh drain.
Old-version removal preserves the successor's exports. This remains private
allocator state under actual BusyBox workload; live-path replacement is zero.

```sh
python3 experiments/rt-component-runtime/run_load.py --effects --out results/rt-loaded-effects-NEW
python3 experiments/rt-component-runtime/extract_loaded_effects.py
```

[Independent loading with layout migration](../../../experiments/rt-component-runtime/loaded-layout-analysis.md) connects
actual loaded allocator programs to the existing BTF-generated 32-to-40-byte
migration, inverse and publication journal. Separate native/eBPF KVM matches
eight layout publications and 272 source calls. Cancellation and partial
publication retain completed old state and the candidate descriptor; unsupported
reverse migration refuses, and stale tokens or another loaded reference cannot
publish or abort the current migration. Ordinary source calls access their typed
owned map directly. Live BusyBox-path replacement remains zero.

```sh
python3 experiments/rt-component-runtime/run_load.py --layout --out results/rt-loaded-layout-NEW
python3 experiments/rt-component-runtime/extract_loaded_layout.py
```

[Independently loaded mapping accounting](../../../experiments/rt-component-runtime/vm-loaded-analysis.md) applies that
loading, quiescence and registration protocol to admitted Linux
`vm_stat_account`. One full private `mm_struct` stays shared between independently
loaded versions; its nonzero accounting state survives loading, failed
publication and old-descriptor retirement. Separate native/eBPF KVM matches
272 source calls, eight switches and complete storage under 128 acknowledged
BusyBox workloads. The allocator layout regression passes. Live Linux routing
and the measured replaceable share remain unchanged.

```sh
python3 experiments/rt-component-runtime/run_load.py --vm --out results/rt-vm-loaded-NEW
python3 experiments/rt-component-runtime/extract_vm_loaded.py
```

[Accepted inputs across independent loading](../../../experiments/rt-component-runtime/loaded-arrivals-analysis.md) joins
the existing compiled arrival protocol to independently loaded allocator
layouts. Complete scalar inputs survive loading, old-call drain, cancelled
copying and partial publication rollback. Separate native/eBPF KVM matches
144 accepted/completed operations and 304 source calls; stale dispatch and
completion commands preserve reused records. The old descriptor retires with
a new accepted segment pending. The preceding layout mode passes again.
Live BusyBox entry binding and the replaceable share remain unchanged.

```sh
python3 experiments/rt-component-runtime/run_load.py --layout --arrivals --out results/rt-loaded-arrivals-NEW
python3 experiments/rt-component-runtime/run_load.py --layout --out results/rt-loaded-arrival-regression-NEW
python3 experiments/rt-component-runtime/extract_loaded_arrivals.py --run results/rt-loaded-arrivals-NEW --regression results/rt-loaded-arrival-regression-NEW
```

[Data ownership after complete code removal](../../../experiments/rt-component-runtime/owned-storage-analysis.md) gives
compiled C an independent map reference. A no-reference KVM control loses
completed accounting when fresh code allocates a new map. The repaired native/
eBPF pair preserves every owned byte and map identity across eight complete
removals/reactivations: 17 loads, 16 publications and 304 Linux source calls.
Stale releases refuse after descriptor reuse, and the preceding accounting
mode passes. This remains private state; live BusyBox replacement is zero.

```sh
python3 experiments/rt-component-runtime/run_load.py --vm --storage --out results/rt-owned-storage-NEW
python3 experiments/rt-component-runtime/run_load.py --vm --storage-unpinned --out results/rt-storage-unpinned-NEW
```

The second command is the expected counterexample: the compiled controller
reports lost accounting. See the analysis and `extract_owned_storage.py` for
its separate failed-host, no-reference, repaired and regression records.

[Pending inputs protect data lifetime](../../../experiments/rt-component-runtime/data-arrivals-analysis.md) joins the
compiled storage owner to accepted operations. A zero execution drain still
has unread or claimed input; checked data destruction retains its object.
Separate native/eBPF KVM matches 145 accepted/completed operations, 338 Linux
calls and eight complete code-removal/reactivation intervals. Object-bound
acceptance refuses after destruction, while stale scans and ownership refuse.
The unsafe reference-only control reproduces lost completed state despite
once-only input completion. Both allocator-arrival and storage-only modes pass.

```sh
python3 experiments/rt-component-runtime/run_load.py --data-arrivals --out results/rt-data-arrivals-NEW
python3 experiments/rt-component-runtime/run_load.py --unsafe-data-end --out results/rt-data-arrivals-unsafe-NEW
```

The unsafe command intentionally reports the compiled source mismatch. See
`extract_data_arrivals.py` and the analysis for its failed setup, counterexample,
repaired run and two regressions. Private execution does not increase the live
BusyBox replacement share.

[Every entry of one loaded component](../../../experiments/rt-component-runtime/entry-set-analysis.md) extends the
compiled loader to complete entry sets. Both roots of one accounting object
must admit before publication; a real second-entry verifier rejection leaves
the old version live and its first candidate descriptor owned for rollback.
Separate native/eBPF KVM matches 26 successful loads/closes, eight failed
preparations, nine publications and 288 original Linux calls. Actual held old
syscalls block publication, while a new pending entry permits fresh old-version
retirement. Eight numeric descriptor reuses refuse delayed closes. The full
data-lifetime regression passes and its twelve complete streams match the
preceding pushed run. Complete entry/caller discovery and live BusyBox binding
remain open.

```sh
python3 experiments/rt-component-runtime/run_entry_set.py --out results/rt-entry-set-NEW
python3 experiments/rt-component-runtime/run_load.py --data-arrivals --out results/rt-entry-set-regression-NEW
```

`extract_entry_set.py` retains full state, program shapes, verifier failures,
timings, regression comparisons and all five failed setup/diagnostic attempts.

[Registrations before entry retirement](../../../experiments/rt-component-runtime/entry-set-effects-analysis.md) connects
the complete loaded set to its actual retained effect journal. The control that
omits journal removal leaves two targets after both descriptors close. The
protected separate native/eBPF KVM pair matches 26 loads/closes, nine publications
and 288 original Linux calls, with eight partial-publication reversals and nine
journal removals. A failed current inverse retains both descriptors and closed
admission; removing old journals preserves replacement targets. Both source
objects and the unsafe/repaired manager are byte-identical. The preceding
loading mode passes and all four complete streams match its pushed run.

```sh
python3 experiments/rt-component-runtime/run_entry_set.py --effects --out results/rt-entry-set-effects-NEW
python3 experiments/rt-component-runtime/run_entry_set.py --unsafe-remove --out results/rt-entry-set-effects-unsafe-NEW
```

The unsafe command completes both negative boots with expected residual-target
failures. `extract_entry_set_effects.py` records the complete journals, program
shapes, costs, regression and the first launch's producer cleanup failure. These
are runtime export registrations; source callback/timer/work discovery and live
BusyBox binding remain open.

[Migration of every loaded entry](../../../experiments/rt-component-runtime/entry-set-layout-analysis.md) connects the
allocator's admitted 32/40-byte layouts to the complete-entry journal runtime.
Begin retains both members and its actual journal through generated copying,
cancellation, rollback and publication. Separate native/eBPF KVM matches 288
original Linux calls, eight cancellations after copying, eight partial
publication reversals, four inverse-domain refusals and 32 stale/wrong-set
commands. Both entries publish with one layout, and old journal retirement
preserves new targets. The preceding accounting mode passes and all six streams
match its pushed run. Live BusyBox replacement remains zero.

```sh
python3 experiments/rt-component-runtime/run_entry_set.py --layout --out results/rt-entry-set-layout-NEW
```

`extract_entry_set_layout.py` retains complete objects, journals and transactions,
the generated BTF plan, program admissions, costs and preceding regression. The
source provider objects match the previously admitted allocator pair. One private
object without aliases is covered; real per-CPU/user/producer discovery stays open.

[Accepted inputs across complete-entry layouts/CSVs](../../../experiments/rt-component-runtime/entry-set-arrivals-analysis.md)
applies the existing compiled arrival protocol to the complete two-entry
allocator component, its actual registration journal and generated 32/40-byte
migration. Separate native/eBPF KVM matches 152 accepted/completed inputs,
304 original Linux calls, 696 complete arrival states and all object/journal
states. Waiting inputs survive loading, cancellation and partial publication;
a claimed new entry and another waiting input survive closing both old
program descriptors. Both new roots execute queued work once. Saved acceptance
and claimant tokens reject reused-record commands. The source objects are
byte-identical to the previous layout run. The preceding layout differential
passes and complete streams match its pushed evidence. A retained native-only
failure expected EALREADY before the closed admission gate's actual EAGAIN;
repair changes only diagnostic expectations. Source continuations, complete
user/producer/alias discovery and live BusyBox binding remain open.

```sh
python3 experiments/rt-component-runtime/run_entry_set.py --arrivals --out results/NEW-RUN
python3 experiments/rt-component-runtime/run_entry_set.py --layout --out results/NEW-REGRESSION
python3 experiments/rt-component-runtime/extract_entry_set_arrivals.py \
  --run results/NEW-RUN --failed results/rt-entry-set-arrivals-20261013-01 \
  --regression results/NEW-REGRESSION
```

[Independently loaded runtime replacement/CSVs](../../../experiments/rt-component-runtime/entry-set-runtime-analysis.md)
replace and close the complete loaded allocator manager graph through a separate
compiled handover. Four actual held runtime calls and four saved migration
continuations retain their original code until completion. Nine runtime
loads/closes and eight replacements match separate native/eBPF KVM, alongside
152 accepted/completed inputs, 304 original Linux calls and 34 full runtime
control states. Source objects are byte-identical; all 11 preceding arrival
streams match their pushed run. Actual BTF publication now includes explicitly
supplied owned storage types. Host equal-size reordered storage changes that
contract despite an unchanged prototype, and missing storage refuses. Equivalent
linked declarations no longer falsely abort preparation. Unsupported-transition
and license-symbol diagnostic failures are retained. Runtime layouts and the
independent handover remain fixed, with general discovery and live binding open.

```sh
python3 experiments/rt-component-runtime/run_entry_set.py --runtime-handover --out results/NEW-RUN
python3 experiments/rt-component-runtime/test_runtime_storage_contract.py --run results/NEW-RUN
python3 experiments/rt-component-runtime/run_entry_set.py --arrivals --out results/NEW-REGRESSION
python3 experiments/rt-component-runtime/extract_entry_set_runtime.py \
  --run results/NEW-RUN --host-failure results/rt-entry-set-runtime-20261013-01 \
  --native-failure results/rt-entry-set-runtime-20261013-02 --regression results/NEW-REGRESSION
```

[Four-record CPU-local migration/CSVs](../../../experiments/rt-component-runtime/entry-set-percpu-analysis.md) apply the
complete loaded entry set to actual per-CPU maps on four KVM CPUs. Each accepted
operation retains its CPU selection; both source variants execute on every CPU.
Separate native/eBPF guests match 152 entries/304 original allocator calls, with
other-CPU cells unchanged after every entry. Publication waits for all four
copies; cancellation preserves active state and arrivals, and the final inverse
can refuse after three inactive copies. Full CPU matrices, all transaction and
journal bytes match. The prior runtime-handover differential passes and its
13 streams match pushed evidence. Syntax/C++-interface and root-call relocation
failures are retained. The report distinguishes actual function-table rejection
from the earlier unknown-opcode diagnostic. No new compiler/verifier rule,
KOperation, native-set entry or whole-image batch is added; live binding stays open.

```sh
python3 experiments/rt-component-runtime/run_entry_set.py --percpu --out results/NEW-RUN
python3 experiments/rt-component-runtime/run_entry_set.py --runtime-handover --out results/NEW-REGRESSION
python3 experiments/rt-component-runtime/extract_entry_set_percpu.py \
  --run results/NEW-RUN --syntax-failure results/rt-entry-set-percpu-20261013-01 \
  --linkage-failure results/rt-entry-set-percpu-20261013-02 \
  --entry-failure results/rt-entry-set-percpu-20261013-03 --regression results/NEW-REGRESSION
```

[Two retained CPU-local calls and joint drain/CSVs](../../../experiments/rt-component-runtime/entry-set-concurrent-analysis.md)
exercise the loaded allocator set with two actual source syscalls on different
CPUs and a third accepted input waiting. Releasing only the first call still
refuses migration, publication and retirement. Both must finish before the
four-record migration and complete entry/journal publication. Separate native
and compiled KVM match 160 inputs, 320 original calls and 32 full holder/input
observations. The previous four-record test remains unchanged. The callback
context range failure is retained and repaired without changing verifier rules.
These remain private allocator objects; live BusyBox replacement remains open.

```sh
python3 experiments/rt-component-runtime/run_entry_set.py --concurrent --out results/NEW-RUN
python3 experiments/rt-component-runtime/run_entry_set.py --percpu --out results/NEW-REGRESSION
python3 experiments/rt-component-runtime/extract_entry_set_concurrent.py \
  --run results/NEW-RUN --regression results/NEW-REGRESSION \
  --attempts results/rt-entry-set-concurrent-20261013-01 \
  results/rt-entry-set-concurrent-20261013-02 results/rt-entry-set-concurrent-20261013-03
```

[CPU-local runtime handover/CSVs](../../../experiments/rt-component-runtime/percpu-runtime-analysis.md) replace the actual
loaded allocator manager while two old source calls retain pointers, and while
saved migration continuations finish a successful four-record publication.
Separate native/eBPF KVM match nine manager loads/closes, 160 completed inputs,
320 original calls, 24 joint manager/data observations and unchanged physical
map IDs. Source component objects are byte-identical to the preceding concurrent
step. The map-name reuse failure and its repair are retained. Existing concurrent
and global-storage runtime tests remain the regressions; live binding stays open.

```sh
python3 experiments/rt-component-runtime/run_entry_set.py --concurrent --runtime-handover --out results/NEW-RUN
python3 experiments/rt-component-runtime/run_entry_set.py --concurrent --out results/NEW-CONCURRENT-REGRESSION
python3 experiments/rt-component-runtime/run_entry_set.py --runtime-handover --out results/NEW-GLOBAL-REGRESSION
python3 experiments/rt-component-runtime/extract_entry_set_concurrent.py \
  --run results/NEW-RUN --regression results/NEW-CONCURRENT-REGRESSION \
  --baseline results/rt-entry-set-concurrent-20261013-04 \
  --runtime-regression results/NEW-GLOBAL-REGRESSION --prefix percpu-runtime \
  --attempts results/rt-percpu-runtime-20261013-01 results/rt-percpu-runtime-20261013-02
```

[Two producers across rollback and replacement/CSVs](../../../experiments/rt-component-runtime/racing-arrivals-analysis.md)
exercise concurrent acceptance when migration releases its writer. Both KVM
guests finish 168 inputs/336 original Linux calls, with distinct per-caller
replies and complete input preservation through cancellation, journal rollback,
layout publication and old descriptor closure. The shared-reply diagnostic
reproduces a stale claim while retaining the waiting input. Original source
objects are byte-identical; the composite runtime regression retains all 18
complete streams. Live BusyBox entry binding remains open.

```sh
python3 experiments/rt-component-runtime/run_entry_set.py --racing-arrivals --out results/NEW-RUN
python3 experiments/rt-component-runtime/run_entry_set.py --unsafe-response --out results/NEW-COUNTEREXAMPLE
python3 experiments/rt-component-runtime/run_entry_set.py --concurrent --runtime-handover --out results/NEW-REGRESSION
python3 experiments/rt-component-runtime/extract_entry_set_concurrent.py \
  --run results/NEW-RUN --regression results/NEW-REGRESSION \
  --baseline results/rt-percpu-runtime-20261013-03 \
  --response-counterexample results/NEW-COUNTEREXAMPLE --prefix racing-arrivals
```

The published extract also supplies `--response-first
results/rt-racing-response-20261013-01` and `--interrupted
results/rt-racing-arrivals-20261013-01` to retain the earlier diagnostic and
incomplete transfer. Producer tickets can be assigned in either order; the
extract compares their identity and complete preservation within each guest
and retains both full unprojected histories.

[Concurrent claims after allocator layout publication/CSVs](../../../experiments/rt-component-runtime/racing-claims-analysis.md)
replace the queued input's sequential claim/duplicate check with two callers
on different CPUs. Both KVM guests obtain one claim and one busy refusal in
each of eight pairs. One pending reservation survives both old descriptor closes,
then executes and completes once. All preceding component state streams remain
equal with the existing producer-ticket projection. Source objects are
byte-identical; manager executable sections match. Live BusyBox binding and
claims through distinct execution slots remain open.

```sh
python3 experiments/rt-component-runtime/run_entry_set.py --racing-claims --out results/NEW-RUN
python3 experiments/rt-component-runtime/extract_entry_set_concurrent.py \
  --run results/NEW-RUN --state-baseline results/rt-racing-arrivals-20261013-02 \
  --regression results/rt-racing-runtime-regression-20261013-01 \
  --baseline results/rt-percpu-runtime-20261013-03 \
  --attempts results/rt-racing-claims-20261013-01 --prefix racing-claims
```

The regression argument here rechecks retained manager-handover evidence;
it does not run a new guest. Complete object bytes can differ through generated
migration debug directories even when executable sections match.

[Execution ticket collision and repair/CSVs](../../../experiments/rt-component-runtime/slot-tokens-analysis.md) reproduce
a false zero with two actual source calls still running: per-slot counters
issued the same ticket and accepted crossed completions. Product runtime C now
uses the inventory writer's sequence for distinct reservation tickets. Both KVM
guests reject all sixteen crossed completions, finish 168 inputs/336 original
calls and pass a fresh actual-manager replacement regression. Original source
objects remain unchanged. The former image/library tree was removed by cleanup;
the commands below reuse a retained L1 image and library in place. Live BusyBox
binding remains open.

```sh
python3 experiments/rt-component-runtime/run_entry_set.py --unsafe-slot-tokens \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a --out results/NEW-COUNTEREXAMPLE
python3 experiments/rt-component-runtime/run_entry_set.py --slot-tokens --racing-claims \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a --out results/NEW-RUN
python3 experiments/rt-component-runtime/run_entry_set.py --concurrent --runtime-handover \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a --out results/NEW-REGRESSION
python3 experiments/rt-component-runtime/extract_entry_set_concurrent.py \
  --run results/NEW-RUN --regression results/NEW-REGRESSION \
  --baseline results/rt-percpu-runtime-20261013-03 \
  --state-baseline results/rt-racing-claims-20261013-02 \
  --slot-counterexample results/NEW-COUNTEREXAMPLE \
  --attempts results/rt-slot-tokens-unsafe-20261013-01 --prefix slot-tokens
```

The negative mode restores only three small old runtime sources for compiled
replay. Execution tickets now differ from old histories; extraction compares
conserved Linux state/counts to those baselines and checks each new guest's
complete ticket/holder histories against its native oracle.

[Finish input and execution together/CSVs](../../../experiments/rt-component-runtime/bound-completion-analysis.md)
add product `ebpfos_arrival_complete_bound`, now the allocator arrival mode's
default terminal operation. It validates both records before completing either.
The previous composition changes input state before a wrong-slot release fails;
the negative KVM pair retains that partial result. Both repaired guests refuse
eight mismatches and 168 pending completions, finish 168 inputs/336 original
calls and produce one success/one already-done result in eight finisher races.
Actual manager replacement passes on the new path. Live BusyBox binding remains
open. Each source effect must finish first; retry completion alone.

```sh
python3 experiments/rt-component-runtime/run_entry_set.py --unsafe-completion \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a --out results/NEW-COUNTEREXAMPLE
python3 experiments/rt-component-runtime/run_entry_set.py --racing-completions \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a --out results/NEW-RUN
python3 experiments/rt-component-runtime/run_entry_set.py --completion-checks --concurrent --runtime-handover \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a --out results/NEW-REGRESSION
python3 experiments/rt-component-runtime/extract_entry_set_concurrent.py \
  --run results/NEW-RUN --regression results/NEW-REGRESSION \
  --baseline results/rt-slot-runtime-regression-20261013-01 \
  --state-baseline results/rt-slot-tokens-20261013-01 \
  --completion-counterexample results/NEW-COUNTEREXAMPLE \
  --attempts results/rt-completion-pair-unsafe-20261013-01 --prefix bound-completion
```

The [pending-input return measurement](../../../experiments/rt-component-runtime/pending-defer-analysis.md) adds a compiled
writer operation that releases a pending bound reservation and returns its
accepted input to waiting together. A separate release stranded the input as
claimed in both KVM guests. Two dispatchers now produce one successful return
and one stale reply; the later claim has a fresh ticket, while executing and
completed inputs refuse. The manager regression returns pending inputs while
admission is closed, then preserves them on reopening. Neither path repeats
source work. Live BusyBox entry binding remains open.

```sh
python3 experiments/rt-component-runtime/run_entry_set.py --unsafe-defer \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a \
  --out results/rt-pending-defer-unsafe-NEW
python3 experiments/rt-component-runtime/run_entry_set.py --racing-deferrals \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a \
  --out results/rt-pending-defer-NEW
python3 experiments/rt-component-runtime/run_entry_set.py --runtime-handover \
  --completion-checks --defer-closed \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a \
  --out results/rt-pending-defer-runtime-NEW
python3 experiments/rt-component-runtime/extract_entry_set_concurrent.py \
  --run results/rt-pending-defer-NEW --regression results/rt-pending-defer-runtime-NEW \
  --baseline results/rt-bound-completion-runtime-20261013-01 \
  --state-baseline results/rt-bound-completion-20261013-01 \
  --defer-counterexample results/rt-pending-defer-unsafe-NEW --prefix pending-defer
```

The [pending-input layout handoff](../../../experiments/rt-component-runtime/pending-handoff-analysis.md) keeps an old
pending reservation after two actual old calls finish. It alone blocks copying,
publication and retirement. The compiled handback returns its input to waiting;
that complete input survives copy cancellation, registration rollback and joint
layout publication. Only a fresh ticket enters the replacement, and the input
executes once after all old descriptors close. The same protocol runs while the
actual compiled manager is replaced. Runtime and source code remain unchanged;
this integrates the previously verified operations across a layout change.

```sh
python3 experiments/rt-component-runtime/run_entry_set.py --racing-deferrals \
  --pending-handoff --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a \
  --out results/rt-pending-handoff-NEW
python3 experiments/rt-component-runtime/run_entry_set.py --runtime-handover \
  --completion-checks --defer-closed --pending-handoff \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a \
  --out results/rt-pending-handoff-runtime-NEW
python3 experiments/rt-component-runtime/extract_entry_set_concurrent.py \
  --run results/rt-pending-handoff-NEW --regression results/rt-pending-handoff-runtime-NEW \
  --state-baseline results/rt-pending-defer-20261013-01 \
  --baseline results/rt-pending-defer-runtime-20261013-01 --prefix pending-handoff
```

The [migration command ownership measurement](../../../experiments/rt-component-runtime/abort-command-analysis.md)
reproduces a held old abort terminating a newer transaction in both KVM guests.
Compiled product C now claims abort/publish command phases and validates the
retained token after that claim. Competing abort/publication refuses while an
abort owns the journal; retry and inverse failure preserve exclusion. A bounded
diagnostic hold interrupts the actual API after command ownership, and is
compiled only in these tests. Native Linux runs separately. The historical
algorithm lives only in `migration_abort_legacy.c`; it is never a fallback.

```sh
python3 experiments/rt-component-runtime/run_entry_set.py --unsafe-abort \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a \
  --out results/rt-abort-command-unsafe-NEW
python3 experiments/rt-component-runtime/run_entry_set.py --racing-deferrals \
  --pending-handoff --abort-ownership \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a \
  --out results/rt-abort-command-NEW
python3 experiments/rt-component-runtime/run_entry_set.py --runtime-handover \
  --completion-checks --defer-closed --pending-handoff --abort-ownership \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a \
  --out results/rt-abort-command-runtime-NEW
python3 experiments/rt-component-runtime/extract_entry_set_concurrent.py \
  --run results/rt-abort-command-NEW --regression results/rt-abort-command-runtime-NEW \
  --state-baseline results/rt-pending-handoff-20261013-01 \
  --baseline results/rt-pending-handoff-runtime-20261013-02 \
  --abort-counterexample results/rt-abort-command-unsafe-NEW --prefix abort-command
```

The [copy-store ownership measurement](../../../experiments/rt-component-runtime/copy-command-analysis.md) extends the
command protocol through BTF-generated stores and their completed-object index.
A held former copy executes stores after an abort returns in both KVM guests.
The product C copy claim now excludes abort, publication, another copy and
transaction reuse until stores and progress finish. Replaying that completed
index refuses without stores. Migrator failure releases the command but keeps
the transaction writer for repair; actual code retirement requires the call
to return. Diagnostic holds reuse the test command channel and disappear from
production builds. Live BusyBox entry binding remains open.

```sh
python3 experiments/rt-component-runtime/run_entry_set.py --unsafe-copy \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a \
  --out results/rt-copy-command-unsafe-NEW
python3 experiments/rt-component-runtime/run_entry_set.py --racing-deferrals \
  --pending-handoff --copy-ownership \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a \
  --out results/rt-copy-command-NEW
python3 experiments/rt-component-runtime/run_entry_set.py --runtime-handover \
  --completion-checks --defer-closed --pending-handoff --copy-ownership \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a \
  --out results/rt-copy-command-runtime-NEW
python3 experiments/rt-component-runtime/extract_entry_set_concurrent.py \
  --run results/rt-copy-command-NEW --regression results/rt-copy-command-runtime-NEW \
  --state-baseline results/rt-abort-command-20261013-02 \
  --baseline results/rt-abort-command-runtime-20261013-01 \
  --copy-counterexample results/rt-copy-command-unsafe-NEW --prefix copy-command
```

The [journal retention measurement](../../../experiments/rt-component-runtime/retention-analysis.md) holds the component
wrapper after it selects a recovery disposition, before retaining the journal.
The historical wrapper releases ownership too early and marks a newer migration
ready. Product C now prepares the journal under its owned command, retains
component metadata, and completes the binding/writer last. Both abort and
publication are held during this retention. Refused commands leave complete
transaction, registration, inputs and data unchanged. The historical wrapper
is diagnostic-only `entry_set_migration_legacy.c`. Live BusyBox binding remains
open.

```sh
python3 experiments/rt-component-runtime/run_entry_set.py --unsafe-retention \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a \
  --out results/rt-retention-unsafe-NEW
python3 experiments/rt-component-runtime/run_entry_set.py --racing-deferrals \
  --pending-handoff --retention-ownership \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a \
  --out results/rt-retention-NEW
python3 experiments/rt-component-runtime/run_entry_set.py --runtime-handover \
  --completion-checks --defer-closed --pending-handoff --retention-ownership \
  --kernel-build .build/p-native-source-prototypes-20261013/image \
  --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a \
  --out results/rt-retention-runtime-NEW
python3 experiments/rt-component-runtime/extract_entry_set_concurrent.py \
  --run results/rt-retention-NEW --regression results/rt-retention-runtime-NEW \
  --state-baseline results/rt-copy-command-20261013-01 \
  --baseline results/rt-copy-command-runtime-20261013-01 \
  --retention-counterexample results/rt-retention-unsafe-NEW --prefix retention
```

## Single-program journal retention

The remaining single-program wrapper now retains its registration journal and
reference disposition before migration releases its command and writer. The
same chosen allocator component is tested through the existing single-entry
loader, with independently loaded old/new objects and generated 32-to-40-byte
migration. Separate native/eBPF KVM reproduces the old wrapper marking a newer
transaction prepared, then verifies held abort/publication exclusion and the
layout-and-arrival regression. Live BusyBox binding remains zero.
[Analysis and CSVs](../../../experiments/rt-component-runtime/program-retention-analysis.md) record all six raw roots.

```sh
python3 experiments/rt-component-runtime/run_load.py --unsafe-retention --out results/RT-OLD-WRAPPER
python3 experiments/rt-component-runtime/run_load.py --program-retention --out results/RT-FIXED
python3 experiments/rt-component-runtime/run_load.py --layout --arrivals --out results/RT-REGRESSION
python3 experiments/rt-component-runtime/extract_program_retention.py --run results/RT-FIXED --counterexample results/RT-OLD-WRAPPER --regression results/RT-REGRESSION
```

The default image is `.build/p-native-source-prototypes-20261013/image` and the
existing libbpf is `.build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a`;
`--kernel-build` and `--libbpf` can select another existing build. Neither is
copied. Diagnostic hooks and the historical wrapper are absent from production.

## Registered export selection at entry admission

`ebpfos_execution_begin_registered` selects the current export and reserves its
pending execution under the same inventory writer. A delayed sampled-target
control executes old allocator code under a new-version reservation and changes
inactive old-layout state. The repaired path selects the published version;
its unexecuted reservation blocks current registration removal and descriptor
close until actual source return. Separate native/eBPF KVM and combined journal
retention pass. [Analysis and 18 CSVs](../../../experiments/rt-component-runtime/registered-entry-analysis.md) retain the
seven raw roots, including the failed host/native attempts. Live BusyBox binding
remains zero; Linux callback/timer producers are not covered by this export test.

```sh
python3 experiments/rt-component-runtime/run_load.py --unsafe-registered-entry --out results/RT-SAMPLED-TARGET
python3 experiments/rt-component-runtime/run_load.py --registered-entry --out results/RT-REGISTERED
python3 experiments/rt-component-runtime/run_load.py --registered-entry --program-retention --out results/RT-REGISTERED-JOURNAL
python3 experiments/rt-component-runtime/extract_registered_entry.py --run results/RT-REGISTERED --counterexample results/RT-SAMPLED-TARGET --regression results/RT-REGISTERED-JOURNAL
```

## Accepted inputs dispatched through registered exports

`ebpfos_arrival_begin_registered` claims the exact accepted input, selects its
current registered target and reserves pending execution under one writer.
Its ticket works with bound completion and pre-execution deferral. The
separate-ticket diagnostic correctly refuses bound completion after actual
source work; the compound path preserves the input through migration/rollback,
returns it to waiting, obtains fresh selection and completes it once. Separate
native/eBPF KVM, combined journal retention and the existing registered-entry
regression pass. [Analysis and 19 CSVs](../../../experiments/rt-component-runtime/registered-input-analysis.md) retain all
seven raw roots. Live BusyBox replacement remains zero.

```sh
python3 experiments/rt-component-runtime/run_load.py --unsafe-registered-arrivals --out results/RT-SEPARATE-TICKETS
python3 experiments/rt-component-runtime/run_load.py --registered-arrivals --out results/RT-REGISTERED-INPUT
python3 experiments/rt-component-runtime/run_load.py --registered-arrivals --program-retention --out results/RT-REGISTERED-INPUT-JOURNAL
python3 experiments/rt-component-runtime/run_load.py --registered-entry --out results/RT-ENTRY-REGRESSION
python3 experiments/rt-component-runtime/extract_registered_input.py --run results/RT-REGISTERED-INPUT --counterexample results/RT-SEPARATE-TICKETS --regression results/RT-REGISTERED-INPUT-JOURNAL --entry-regression results/RT-ENTRY-REGRESSION
```

## Deferred registered inputs across a layout publication

An accepted input first reserves the old export, returns to waiting before
source execution, survives copy cancellation and registration rollback, then
selects the new export after generated migration. Both layout directions run;
the reverse also refuses an unsupported prefix. The old program closes while
the input holds the new pending version, before its one source entry and bound
completion. BusyBox requests 129/130 remain unacknowledged until those cycles
finish. Separate native/eBPF KVM and held journal checks pass.
[Analysis and 17 CSVs](../../../experiments/rt-component-runtime/registered-handoff-analysis.md) retain final, earlier
post-workload and failed host-preparation evidence. The product APIs need no
algorithm change. Live BusyBox entry binding remains zero.

```sh
python3 experiments/rt-component-runtime/run_load.py --registered-handoff --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-LAYOUT-HANDOFF
python3 experiments/rt-component-runtime/run_load.py --registered-handoff --program-retention --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-LAYOUT-HANDOFF-JOURNAL
python3 experiments/rt-component-runtime/extract_registered_handoff.py --run results/RT-LAYOUT-HANDOFF --regression results/RT-LAYOUT-HANDOFF-JOURNAL
```

## Registered accounting requests without the diagnostic entry hold

`--vm --registered-direct` submits all 128 BusyBox-generated page counts through
compiled acceptance, registered selection and bound completion. Eight additional
inputs exercise switching, pending deferral and fresh selection. The actual
admitted manager has no registered-entry test hook or hold map; source calls
remain direct. Separate native/eBPF KVM passes 136 accepted/completed inputs and
288 Linux calls per guest. The allocator's layout handoff and held journal also
pass with the registered-entry hook absent.
[Analysis and 24 CSVs](../../../experiments/rt-component-runtime/registered-direct-analysis.md) preserve complete input and
source storage, timing, original providers and earlier controls. Private objects
and test-run contexts remain distinct from live BusyBox entry binding, whose
measured replaceable share is zero.

```sh
python3 experiments/rt-component-runtime/run_load.py --vm --registered-direct --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-VM-REGISTERED
python3 experiments/rt-component-runtime/run_load.py --registered-direct --registered-handoff --program-retention --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-DIRECT-LAYOUT
python3 experiments/rt-component-runtime/extract_registered_direct.py --run results/RT-VM-REGISTERED --regression results/RT-DIRECT-LAYOUT --prior results/rt-vm-registered-direct-20261013-01
```

## Registered inputs retain owned data while code is absent

`--registered-storage` joins object-bound acceptance and complete data inspection
to registered dispatch. Eight waiting inputs retain completed accounting after
every component program closes, then select fresh compatible code over the same
object and complete once. A final claimed client input also retains data after
its actual source frame ends. Separate native/eBPF KVM matches 145 inputs,
338 original calls, 17 loads/closes and 16 publications. Nine pending destruction
and nine stale-scan refusals protect the object; final completion permits removal.
[Analysis and 24 CSVs](../../../experiments/rt-component-runtime/registered-storage-analysis.md) retain full state, actual
map identity, timing, preparation recovery and the allocator layout regression.
The product algorithms stay unchanged; live BusyBox entry binding remains open.

```sh
python3 experiments/rt-component-runtime/run_load.py --registered-storage --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-REGISTERED-STORAGE
python3 experiments/rt-component-runtime/run_load.py --registered-direct --registered-handoff --program-retention --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-STORAGE-LAYOUT
python3 experiments/rt-component-runtime/extract_registered_storage.py --run results/RT-REGISTERED-STORAGE --regression results/RT-STORAGE-LAYOUT --attempt results/rt-registered-storage-20261013-01
```

## Rotate the sole owned-data reference while code is absent

[Analysis and CSVs](../../../experiments/rt-component-runtime/storage-rotation-analysis.md): product C acquires a new map
descriptor before closing the old one, then publishes its fresh ownership handle
under the input/data writer. Failed old close retains an explicit owned spare
for cleanup; no error return loses an acquired descriptor. Separate native/eBPF
KVM passes eight absent-code rotations with waiting input and complete accounting
bytes preserved, sixteen acquisition/capacity refusals, eight close-failure
cleanups and forty stale commands. All 145 accepted inputs complete once through
338 original Linux calls; 128 requests come from BusyBox. Allocator regression
passes both generated layout directions and rollback, with sixteen unchanged
lifecycle streams. Fifty-one full-stream comparisons pass. Actual manager work
is 7,710, regression 11,668, with unchanged limits. Rotation medians are
1.455/2.865 us native/compiled; no live BusyBox replacement is claimed.

## Replace the accounting runtime over retained input and data

[Analysis and CSVs](../../../experiments/rt-component-runtime/reference-handover-analysis.md): the independent compiled C
owner now replaces the actual reference-management program while the accounting
component has no code, one input waits and its object has one owned descriptor.
Both KVM guests pass eight held runtime calls/replacements, nine actual runtime
loads/closes and 64 refusals. The replacement preserves all input, execution
and full accounting bytes, then rotates the descriptor, loads fresh source code
and handles partial registration rollback. All 145 inputs complete once through
338 original Linux calls, including 128 BusyBox requests. Allocator regression
passes both layout directions, held/saved runtime calls and rollback; twenty-nine
preceding streams stay unchanged. Eighty-one comparisons pass. A host controller
initialization error stops before KVM; its repaired pair passes. Actual manager
work is 7,993, independent owner 1,404, with unchanged limits. Runtime publication
medians are 24.720/6.581 us native/compiled, including boundary/transport work.
No live BusyBox entry replacement is claimed.

## Accept input while runtime admission is closed

[Analysis and CSVs](../../../experiments/rt-component-runtime/runtime-parking-analysis.md): a stable compiled entry shares
the typed input inventory and calls product object-bound acceptance independently
of either replaceable manager. Both KVM guests accept eight scalar operations
while an old runtime call is held and admission closed, preserve them through
runtime replacement/source loading/registration rollback, and complete them once
through original Linux code. All 153 inputs complete through 354 source calls;
128 requests come from BusyBox. A complete scan counts both pending inputs and
refuses data destruction. The initial native run finds an old fixture assumption
of one waiter; corrected parking mode expects two, while fresh regression keeps
one and all twenty-three preceding streams unchanged. There are 114 comparisons,
including retained allocator layout/rollback evidence. Stable entry work is 113
instructions, management remains 7,993, with unchanged limits. Acceptance medians
are 1.070/3.260 us native/compiled. No live BusyBox entry binding is claimed.

## Incoming work racing with object removal

[Analysis and CSVs](../../../experiments/rt-component-runtime/parking-removal-analysis.md): separate native/eBPF KVM tests
both actual writer orders on distinct CPUs. Acceptance first invalidates a zero
scan and retains its object until original Linux code completes the operation
once. Removal first closes the owned descriptor; retry refuses input without
changing its record. All 154 inputs complete through 356 source calls, with zero
failures and 108 comparisons. The new pause exists only in the diagnostic
fixture; fresh regression retains identical executable sections for ordinary
management and parking objects. Runtime publication medians are 1.490/7.170 us
native/compiled, including transport. A closed-descriptor test-reader failure
and a host C++ declaration failure are repaired and retained. Live BusyBox
entry replacement remains open.

## Replace the parking entry itself

[Analysis and 19 CSVs](../../../experiments/rt-component-runtime/parking-handover-analysis.md): an independent instance of
the existing compiled C owner now loads, links, switches and closes both parking
versions. Eight actual acceptance calls block publication until their old frames
return; accepted input survives parking and management replacement, descriptor
rotation and registration rollback. Separate native/eBPF KVM passes 153 inputs,
354 Linux calls, 17 whole-call marker records and 85 comparisons. Parking loads,
closes and publishes nine times, with 80 refusals including incompatible layouts
and retired-descriptor execution. The preceding removal-race regression and
its executable bytecode stay unchanged. Parking publication medians are
1.440/6.745 us native/compiled, including transport. Candidate preparation and
the diagnostic hold are included in this mode's old `accept_ns` field; it is
not a plain acceptance latency. The owner implementations themselves and live
BusyBox entry bindings remain outside this tested replacement set.

## Private replies from the independent owners

[Analysis and 18 CSVs](../../../experiments/rt-component-runtime/owner-replies-analysis.md): the compiled owner entry now
returns each result through its caller's request context. A KVM counterexample
restores the former shared word and loses sixteen reservation tickets when a
second caller overwrites it after writer release. The repaired native/eBPF pair
retains all sixteen tickets and releases each prelude using its own reply. Both
owners continue eight held replacements; 153 inputs complete through 354 Linux
calls. All 148 comparisons pass, including the preceding parking protocol and
four unchanged executable-section controls. Legacy cleanup uses observed test
records and is confined to that diagnostic. Ordinary owner verifier work is
1,391 with unchanged limits; publication medians include transport and do not
isolate ordinary source-call cost. Live BusyBox entry replacement remains open.

## Replacing the parking owner's implementation

The next scoped test uses another instance of the compiled C runtime to own
both versions of the parking owner itself. The old owner drains while a child
parking reservation stays pending in shared owned storage; its returned ticket
then completes that reservation through the new owner. The management and
parking entry replacements continue with their source/input histories intact.
Run `run_load.py --owner-handover` with the retained L1 image and explicit
libbpf path; `--owner-replies` repeats the preceding private-reply protocol.
[Analysis and CSV extracts](../../../experiments/rt-component-runtime/owner-handover-analysis.md) record the separate
native/eBPF KVM outcomes: eight held owner replacements, 250 whole-call markers,
153 completed inputs/354 Linux calls and 132 matching comparisons. All nine
owner programs retain one shared owner-state map. Compiled publication median
is 19.556 us, including transport. Nineteen CSVs retain the evidence; live
BusyBox entry replacement remains open.

## Aborting an owner update and resuming the old owner

`run_load.py --owner-abort` rejects an unpublished owner's layout contract,
closes that candidate and uses the existing compiled reopen operation to resume
the unchanged old binding while its first call is still held. A new old-version
call observes the conserved child reservation, and a fresh candidate then
replaces the owner after its old call returns. `--owner-handover` repeats the
preceding replacement protocol. [Analysis and CSVs](../../../experiments/rt-component-runtime/owner-abort-analysis.md)
retain 180 matching comparisons, eight abort/re-entry trials followed by eight
successful replacements, and 153 completed inputs/354 Linux calls. Compiled
reopen/publication medians are 7.055/6.545 us, including transport. Twenty-one
CSVs record the first run's eight overwritten owner load logs per guest and
the corrected pair's seventeen separate logs. Live BusyBox entry replacement
remains open.

## Failed owner loads while the old call is still active

`run_load.py --owner-load-failure` performs a verifier-refused load and a valid
retry while an old owner call remains held and a child reservation stays pending.
The C loader must leave its reference, handle counter and execution inventory
unchanged on failure. The valid candidate then switches after the old call
returns. `--owner-abort` repeats the previous abort protocol.
[Analysis and CSV extracts](../../../experiments/rt-component-runtime/owner-load-failure-analysis.md) distinguish early
opcode refusal from instruction-analysis refusal and retain the full KVM
ownership/source histories.
All six guests and 201 comparisons pass, including eight refused loads and
valid retries with the old call still held, 153 completed inputs/354 Linux calls,
and fourteen unchanged executable-section controls. The expanded pair separates
zero-instruction opcode refusal from one-instruction unreadable-register
refusal. Compiled publication median is 33.540 us, including transport.
Twenty-three CSVs retain the evidence; live BusyBox entry replacement remains
open.

## Runtime-owner entry registrations, 2026-10-13

[Analysis and 20 CSVs](../../../experiments/rt-component-runtime/owner-effects-analysis.md) apply the existing compiled
program/effect and registered-entry policy to the management, parking and
independent code owners. Each owner journals its two entry routes, selects the
route under the execution writer, publishes both registrations with the new
binding, and removes only its own registration identities before closing code.
The two owner implementations use matching BTF prototypes and owned layouts.
These are runtime entry routes, not Linux callback or timer registrations.

Eight partial publications per guest apply the first route and refuse a stale
second record. The inverse restores both old routes and retains closed
admission and the prepared candidate. Fresh preparation and drain allow retry;
old-code retirement preserves the new routes, and final removal clears both.
Actual held owner calls, saved child tickets and complete accounting state
remain intact. The compiled owner processes 6,552 instructions within the
unchanged 1,000,000 limit. Both builds and all four KVM guests pass; all 143
comparisons pass, including unchanged source/input histories and a fresh
regression of the preceding owner implementation. Publication median is
35.130 us for compiled execution, including transport. Ordinary accounting,
management and parking executable bodies remain unchanged.

```sh
python3 experiments/rt-component-runtime/run_load.py \
  --out results/rt-owner-effects-20261013-01 --owner-effects \
  --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a
python3 experiments/rt-component-runtime/run_load.py \
  --out results/rt-owner-effects-regression-20261013-01 --owner-handover \
  --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a
python3 experiments/rt-component-runtime/extract_owner_effects.py \
  --run results/rt-owner-effects-20261013-01 \
  --regression results/rt-owner-effects-regression-20261013-01
```

Both raw roots retain compressed output and work archives. The component still
uses private state under a BusyBox workload; live BusyBox replacement remains
unverified. This step changes no owned layout during execution, discovers no
additional Linux callers or producers, and adds no original function admission.

## Refused owner inverses and old-version re-entry, 2026-10-13

[Analysis and 22 CSVs](../../../experiments/rt-component-runtime/owner-effect-removal-analysis.md) exercise the existing
compiled owner removal policy with an invalid second inverse record. All nine
refusals preserve both routes, the published reference and its live descriptor.
The first eight restore the exact journal word changed by the test, reopen the
unchanged old implementation, and execute it through both entry routes while
the child's pending ticket and complete source state remain intact. The final
refusal is followed by a successful current-version removal retry. This is
fault-input restoration, not a general journal reconstruction mechanism.

Both builds and all four KVM guests pass. All 156 comparisons pass, including
31 complete unchanged source/child histories, a fresh preceding-ledger
regression and fourteen unchanged executable-section comparisons. The source
still completes 153 inputs through 354 original Linux calls. The owner records
266 whole-call markers, with nine loads/closes/publications, eight held calls,
nine inverse refusals and sixteen successful route resumptions; the child load
attempts return the expected occupied error without modifying its reference.
The C runtime and all emitted programs remain unchanged. Refusal, reopen and
publication medians in the compiled guest are 9.680, 10.210 and 7.570 us,
including transport and state observation. No isolated instruction-cost claim
follows. Live BusyBox-path replacement remains unverified.

```sh
python3 experiments/rt-component-runtime/run_load.py \
  --out results/rt-owner-effect-removal-20261013-01 --owner-effect-removal \
  --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a
python3 experiments/rt-component-runtime/run_load.py \
  --out results/rt-owner-effect-removal-regression-20261013-01 --owner-effects \
  --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a
python3 experiments/rt-component-runtime/extract_owner_effect_removal.py \
  --run results/rt-owner-effect-removal-20261013-01 \
  --regression results/rt-owner-effect-removal-regression-20261013-01
```

Both new raw roots retain compressed output and work archives. The invalid
inverse is a diagnostic cold journal input; no executable binding or source
object is corrupted. This step adds no product algorithm, gate, KOperation,
kernel change, original admission or live BusyBox replacement.

## Exported Linux time normalization under switching, 2026-10-13

[Analysis and 13 CSVs](../../../experiments/rt-component-runtime/time-component-analysis.md) add the BusyBox-path export
`set_normalized_timespec64`. WK records its body and dependency closure admitted.
It owns updates to the two fields of a 16-byte `timespec64`, has no ordinary
callees or source registrations, and has real Linux clock/timer callers. The
native oracle is the exact original function selected from canonical native IR;
the compiled body uses WK's already-prepared unit. No source body is handwritten
or replaced by a native implementation in the compiled guest.

One object per compiled version contains the entry and source subprogram.
Symbol, BTF prototype and all owned layouts bind before publication. Independent
compiled C loads, selects, closes admission, drains, publishes and retires each
version. A held old call blocks switching and close. New-version normalization
runs before old retirement; its completed state survives that close. Both
versions share the actual retained state map. All six guests pass: two complete
time pairs and a fresh preceding accounting pair. All 56 comparisons pass.
Each time guest executes 144 calls, nine loads/closes/publications and eight
held switches. Final state is seconds -4, nanoseconds 999999999. The final
compiled publication median is 6.470 us; ordinary entry-call median is 1.495 us,
including test-run transport. This adds one privately exercised BusyBox-path
function; live BusyBox replacement remains zero. No layout migration is claimed.

```sh
python3 experiments/rt-component-runtime/run_time.py --out results/rt-time-component-20261013-04
python3 experiments/rt-component-runtime/extract_time.py \
  --run results/rt-time-component-20261013-04 \
  --first results/rt-time-component-20261013-03 \
  --regression results/rt-time-component-accounting-regression-20261013-01 \
  --attempts results/rt-time-component-20261013-01 results/rt-time-component-20261013-02
```

The first two host attempts retain the full-translation-unit build failure and
BTF ambiguity caused by a fixture omitting source typedefs. The repaired fixture
uses Linux's actual `time64_t`/`__s64` chain; no linker check is weakened. All raw
output is compressed, and the canonical IR, BTF and image are reused in place.


## Time-component entry registrations

`run_time.py --effects` connects the original Linux time-record component to
compiled C's existing registration journal. Two entry slots select the retained
program under the same entry writer. Publication records both inverses, a
failure at the second slot reverses the first, retiring old code preserves the
new registrations, and final removal clears both before closing the program.
An inverse mismatch retains the old closed graph and descriptor; after restoring
only the diagnostic input, the old entries reopen and execute before a fresh
publication attempt. Ordinary source calls retain their existing direct calls.

[Analysis and CSVs](../../../experiments/rt-component-runtime/time-effects-analysis.md) retain the separate KVM evidence,
the incorrect completed-slot observation and its correction. The function itself
performs no Linux callback, timer or work registration. Source registration
idiom discovery, time-record layout migration and real BusyBox entry routing
remain open.

```sh
python3 experiments/rt-component-runtime/run_time.py --effects --out results/rt-time-effects-new
python3 experiments/rt-component-runtime/run_time.py --out results/rt-time-effects-regression-new
python3 experiments/rt-component-runtime/extract_time_effects.py --run results/rt-time-effects-new --first results/rt-time-effects-20261013-01 --regression results/rt-time-effects-regression-new --attempts results/rt-time-effects-20261013-02
```


## Time-record layout migration

`run_time.py --layout` adds an unsigned eight-byte reserved prefix to the
component's owned time record. The existing C++ LLVM/BTF pass moves the original
Linux member stores from offsets 0/8 to 8/16. The BTF generator emits actual
compiled C forward/reverse copies. The runtime's migration domain owns the
entry registry, copy token, candidate reference and complete single-record
inventory; both entry registrations publish together after the generated copy.
The stable value reply has its own type and retains its existing physical ABI.

[Analysis and CSVs](../../../experiments/rt-component-runtime/time-layout-analysis.md) retain eight held switches, eight
cancellations after copying, eight partial publication rollbacks and four
refused reverse copies with an unchanged destination. A resumed old call changes
current state after cancellation; retries migrate that completed value. Inactive
destinations are filled with known bytes before copying. The fresh preceding
entry-ledger test remains unchanged. Complete real Linux caller/object/alias
closure, live BusyBox routing and physical storage reclamation remain open.

```sh
python3 experiments/rt-component-runtime/run_time.py --layout --out results/rt-time-layout-new
python3 experiments/rt-component-runtime/run_time.py --effects --out results/rt-time-layout-regression-new
python3 experiments/rt-component-runtime/extract_time_layout.py --run results/rt-time-layout-new --first results/rt-time-layout-20261013-02 --regression results/rt-time-layout-regression-new --attempts results/rt-time-layout-20261013-01
```


## BusyBox requests arriving during time-layout changes

`run_time.py --arrivals` parks the actual sixteenth FIFO request from each
BusyBox workload group in compiled C's existing scalar-arrival record. Entry
reservation atomically claims that input and its typed registered target. An
unstarted reservation blocks layout migration until it relinquishes its old
selection; its scalar arguments then survive cancellation, partial publication
rollback, migration and old-code retirement. The same BusyBox request selects
the newly published layout, executes once, completes its actual frame and input
together, then receives its acknowledgement. Executing work cannot be deferred;
stale tickets and duplicate completion cannot replay it.

[Analysis and CSVs](../../../experiments/rt-component-runtime/time-arrivals-analysis.md) retain all eight accepted requests,
160 original Linux calls per guest, the removed redundant-close command and the
fresh unchanged layout regression. This exercises real workload FIFO traffic
through the private compiled component; native kernel BusyBox syscall paths
are still separate and live replacement remains zero.

```sh
python3 experiments/rt-component-runtime/run_time.py --arrivals --out results/rt-time-arrivals-new
python3 experiments/rt-component-runtime/run_time.py --layout --out results/rt-time-arrivals-regression-new
python3 experiments/rt-component-runtime/extract_time_arrivals.py --run results/rt-time-arrivals-new --regression results/rt-time-arrivals-regression-new --counterexample results/rt-time-arrivals-20261013-01
```

## Rejected replacement loads with accepted BusyBox input

`run_time.py --load-failure` holds an actual old time-component call, closes
its entries and accepts the pending BusyBox FIFO request before attempting
a replacement load. Eight diagnostic candidates alternate an invalid opcode
and an uninitialized register read. The existing compiled C loader receives
the stock verifier error and retains the complete owner, old program and both
owned layouts. Restoring the exact emitted instruction permits a valid load;
the accepted request then survives the existing cancellation and publication
rollback schedule and completes once in the new layout.

[Analysis and CSVs](../../../experiments/rt-component-runtime/time-load-failure-analysis.md) retain separate KVM guests,
a fresh preceding arrival regression and raw rejection logs. This exercises
private workload requests; live Linux entry routing remains open. The default
input is now the compressed selected IR retained in the preceding RT result,
after WK retired its original unit. Canonical IR, BTF and images stay in place.

```sh
python3 experiments/rt-component-runtime/run_time.py --load-failure --out results/rt-time-load-failure-new
python3 experiments/rt-component-runtime/run_time.py --arrivals --out results/rt-time-load-failure-regression-new
python3 experiments/rt-component-runtime/extract_time_load_failure.py --run results/rt-time-load-failure-new --regression results/rt-time-load-failure-regression-new --attempt results/rt-time-load-failure-arrivals-regression-20261013-01
```

## Discarding a prepared time component while old calls finish

`run_time.py --prepared-abort` extends the failed-load schedule: an admitted
candidate's supplied layout version fails typed linking, then the compiled
runtime discards that unpublished code while an old entry remains active.
Reopening the unchanged old entries lets the accepted BusyBox input reserve
its old target. It relinquishes that unexecuted reservation before a fresh
candidate is prepared; source work waits for the original active entry to
return. The retained request then survives the existing migration/rollback
schedule and executes once in the new layout. Stale discard/reopen commands
refuse, including when the fresh candidate reuses the discarded descriptor.

[Analysis and sixteen CSVs](../../../experiments/rt-component-runtime/time-prepared-abort-analysis.md) retain four passing
KVM guests and 51 comparisons, including the unchanged preceding failed-load
regression. Source and admitted runtime executable sections remain unchanged.
BusyBox FIFO calls still use private entries; live Linux entry routing remains
open. No new kernel primitive is built.

```sh
python3 experiments/rt-component-runtime/run_time.py --prepared-abort --out results/rt-time-prepared-abort-new
python3 experiments/rt-component-runtime/run_time.py --load-failure --out results/rt-time-prepared-abort-regression-new
python3 experiments/rt-component-runtime/extract_time_prepared_abort.py --run results/rt-time-prepared-abort-new --regression results/rt-time-prepared-abort-regression-new
```

## Timer-wheel bucket calculation under BusyBox work

`run_time.py --wheel` applies the compiled loader and registered-entry switch
to the admitted Linux `calc_wheel_index` body. The original function writes
the owned bucket-expiry field; the component entry retains its returned index
beside it. One object per version contains the original implementation and
the existing compiler's C-ABI export, plus the entry and diagnostic hold.
Eight active old entries block publication and retirement; both entry routes
roll back together after a partial publication failure, then publish a fresh
version using the same owned map. All nine wheel levels, overdue timers, distant
expiry limits and unsigned clock wrap are exercised.

[Analysis and fifteen CSVs](../../../experiments/rt-component-runtime/wheel-component-analysis.md) retain four passing
KVM guests, 30 comparisons and three host-only setup failures. The privately
exercised BusyBox-path original count grows from three to four. Kernel BusyBox
paths still execute natively; live routing and wheel-layout migration remain
open. No new kernel primitive is built.

```sh
python3 experiments/rt-component-runtime/run_time.py --wheel --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-wheel-component-new
python3 experiments/rt-component-runtime/run_time.py --prepared-abort --out results/rt-wheel-time-regression-new
python3 experiments/rt-component-runtime/extract_wheel.py --run results/rt-wheel-component-new --regression results/rt-wheel-time-regression-new --attempts results/rt-wheel-component-20261013-01 results/rt-wheel-component-20261013-02 results/rt-wheel-component-20261013-03
```

The first selected unit comes from WK's already-prepared image in place, using
its existing extractor with one selected function. `--wheel-unit` then reuses
that compressed selection; `--unit-tool` selects the existing project extractor
used for the separate native source. No whole-image preparation/batch or
canonical copy occurs.

## Timer-wheel owned layout migration

`run_time.py --wheel --layout` adds a zero-reserved prefix to the owned wheel
record, moving both original values from offsets 0/8 to 8/16. The scalar-pointer
interface of the original Linux function stays unchanged. Both component entries
compile against their actual layouts, and the existing C++ BTF generator emits
forward/reverse copies. The compiled C migration manager closes both entries,
drains the old call and publishes state, type version and both registrations in
one epoch. Cancellation and partial registration rollback preserve the old
binding and current state; an actual old source call after cancellation updates
the value that the retry must copy. A nonzero reserved prefix refuses reverse
migration before stores. Inactive destinations are poisoned before every copy.

[Analysis and sixteen CSVs](../../../experiments/rt-component-runtime/wheel-layout-analysis.md) retain separate native/eBPF
KVM histories, including the preceding wheel regression. The object inventory is
one private pointer-free record. Linux timer queues, timer/work producers,
escaped object addresses and live BusyBox routes remain further closure work.

```sh
python3 experiments/rt-component-runtime/run_time.py --wheel --layout --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-wheel-layout-new
python3 experiments/rt-component-runtime/run_time.py --wheel --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-wheel-layout-regression-new
python3 experiments/rt-component-runtime/extract_wheel_layout.py --run results/rt-wheel-layout-new --regression results/rt-wheel-layout-regression-new
```

## Timer-wheel input retained across layout changes

`run_time.py --wheel --arrivals` includes the existing compiled C input owner in
the wheel's migration closure. Eight actual BusyBox FIFO requests retain their
unsigned expiry/clock arguments while entries close. An unstarted old selection
blocks migration until it is deferred; the same accepted input survives canceled
copies, partial publication rollback, publication and old-code release, then
selects the new registration, runs the original source once and is acknowledged.
Stale claims and duplicate dispatch/completion refuse without changing input or
replaying its source effect. Both providers, both component executables, BTF
contracts and generated migration remain unchanged.

[Analysis and thirteen CSVs](../../../experiments/rt-component-runtime/wheel-arrivals-analysis.md) retain four passing
separate native/eBPF KVM guests, complete input and execution histories, and the
preceding layout regression. These are workload-derived private entries; real
Linux timer queues, producers and live BusyBox entry routing remain open.

```sh
python3 experiments/rt-component-runtime/run_time.py --wheel --arrivals --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-wheel-arrivals-new
python3 experiments/rt-component-runtime/run_time.py --wheel --layout --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-wheel-arrivals-regression-new
python3 experiments/rt-component-runtime/extract_wheel_arrivals.py --run results/rt-wheel-arrivals-new --regression results/rt-wheel-arrivals-regression-new
```

The extractor also checks that the retained complete controller executable is
unchanged by the measured run's final EOF blank-line cleanup; that retained
comparison is optional for new runs without a post-run cleanup.

## Rejected wheel loads preserve old work and input

`run_time.py --wheel --load-failure` attempts replacement loading after closing
entries and accepting the sixteenth BusyBox FIFO request, while an old wheel
call is still executing. The existing shared C++ diagnostic supplies an invalid
first instruction or an uninitialized-register read; the real compiled C loader
returns the verifier's error. It preserves every owner-prefix byte, both complete
owned records, the accepted input and the live old descriptor. Restoring the
exact emitted instruction loads the valid candidate without consuming a handle
for the rejection. The existing migration, cancellation, registration rollback
and input handover then complete unchanged.

[Analysis and fourteen CSVs](../../../experiments/rt-component-runtime/wheel-load-failure-analysis.md) retain the separate
native/eBPF KVM comparison and preceding arrival regression. Runtime C and all
five admitted executable sections remain unchanged. The source remains the
original Linux wheel calculation. Live Linux timer routing and full caller/
queue/producer closure remain open.

```sh
python3 experiments/rt-component-runtime/run_time.py --wheel --load-failure --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-wheel-load-failure-new
python3 experiments/rt-component-runtime/run_time.py --wheel --arrivals --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-wheel-load-failure-regression-new
python3 experiments/rt-component-runtime/extract_wheel_load_failure.py --run results/rt-wheel-load-failure-new --regression results/rt-wheel-load-failure-regression-new
```

## Withdraw an admitted wheel candidate before publication

`run_time.py --wheel --prepared-abort` closes and withdraws eight verified,
unpublished candidates while old source calls remain active. Old registrations,
complete owned state and accepted BusyBox input survive. Reopening the old
entry allows the waiting input to reserve that old code; both holders block
retirement until the unstarted input defers. Fresh candidates load and publish
normally. Discarded handles cannot execute or release other programs, and a
delayed abort cannot reopen an old binding after publication. All sixteen
observed descriptor-number reuses retain distinct handles/program IDs.

[Analysis and sixteen CSVs](../../../experiments/rt-component-runtime/wheel-prepared-abort-analysis.md) retain four passing
separate native/eBPF KVM guests and the preceding rejected-load regression.
Product C and all five admitted executable sections remain unchanged. The shared
C++ diagnostic takes the wheel's actual request type; its time request default
is retained. Source calls still use the original Linux calculation directly.
Live Linux timer routes and full caller/queue/producer closure remain open.

```sh
python3 experiments/rt-component-runtime/run_time.py --wheel --prepared-abort --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-wheel-prepared-abort-new
python3 experiments/rt-component-runtime/run_time.py --wheel --load-failure --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-wheel-prepared-abort-regression-new
python3 experiments/rt-component-runtime/extract_wheel_prepared_abort.py --run results/rt-wheel-prepared-abort-new --regression results/rt-wheel-prepared-abort-regression-new
```


## Apply the runtime to Linux exec argument limits

`run_time.py --binprm` selects WK's closure-complete `bprm_stack_limits`,
called by Linux's exec paths, and keeps its original implementation. The
existing C++ BTF tool generates the full 408-byte `linux_binprm` declaration
for the private owned record. Each component object contains the original
function as a directly called subprogram. Existing compiled C owns loading,
typed selection, entry closure, whole-call switching, registration rollback
and removal. Eight switches retain the complete record, including `argmin`
after allocation-limit errors. The original function performs no registrations;
the measured ledger covers the runtime's two entry registrations.

[Analysis and sixteen CSVs](../../../experiments/rt-component-runtime/binprm-component-analysis.md) retain eight passing
separate native/eBPF KVM guests, 144 original calls per primary guest, and
complete preceding wheel recovery regressions. Private BusyBox-path originals
exercised by RT grow from four to five. Live Linux exec routing, full record/
caller/reference closure and this record's layout migration remain open.

```sh
python3 experiments/rt-component-runtime/run_time.py --binprm --out results/rt-binprm-new
python3 experiments/rt-component-runtime/run_time.py --wheel --prepared-abort --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-binprm-wheel-regression-new
python3 experiments/rt-component-runtime/run_time.py --binprm --wheel-unit results/rt-binprm-new/source-input.bc.gz --out results/rt-binprm-replay-new
python3 experiments/rt-component-runtime/run_time.py --wheel --prepared-abort --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-binprm-wheel-regression-replay-new
python3 experiments/rt-component-runtime/extract_binprm.py --run results/rt-binprm-replay-new --first results/rt-binprm-new --regression results/rt-binprm-wheel-regression-replay-new --first-regression results/rt-binprm-wheel-regression-new
```


## Migrate the exec component's owned container

`run_time.py --binprm --layout` changes the owned container from 408 to
416 bytes by adding an eight-byte zero prefix. The complete original
`linux_binprm` remains an unchanged inner record; the source entry passes its
new address directly to the unchanged Linux function. Existing compiled C
closes all private users, migrates from actual old/new BTF and publishes both
entry registrations in one epoch. Cancellation resumes old source code;
retry copies its current state. Partial publication restores old routes.

The C++ migration compiler's checked null-pointer policy preserves retained
integers, arrays and bitfields and refuses non-null references before stores.
The test constructs a valid pointer into the owned buffer and verifies both
objects remain unchanged on refusal. Non-default reverse input and stale
inverse registrations also refuse. The contract packager now checks supplied
migration schema types against actual emitted storage BTF; a signed/unsigned
character mismatch found by the report is retained and repaired.

[Analysis and nineteen CSVs](../../../experiments/rt-component-runtime/binprm-layout-analysis.md) cite twelve passing
separate native/eBPF KVM guests and three host preparation failures. The
private inventory is one object without external aliases. Full Linux exec
routing, reference rebasing, source-layout changes and all-user discovery
remain open; privately exercised BusyBox originals stay five, live replacement
zero.

```sh
python3 experiments/rt-component-runtime/run_time.py --binprm --layout --wheel-unit results/rt-binprm-component-20261013-01/source-input.bc.gz --out results/rt-binprm-layout-new
python3 experiments/rt-component-runtime/run_time.py --binprm --wheel-unit results/rt-binprm-component-20261013-01/source-input.bc.gz --out results/rt-binprm-layout-regression-new
python3 experiments/rt-component-runtime/run_time.py --wheel --prepared-abort --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-binprm-layout-wheel-regression-new
```

`--wheel-unit` is the existing option for a compressed selected-function unit;
it also supplies the exec component's selected original. The published
extractor command and retained schema controls are in the analysis.

## Preserve complete exec inputs through replacement

`run_time.py --binprm --arrivals` accepts incoming exec-limit requests while
the entry set is closed, defers a reserved old-version call before execution,
and retains the input through container migration, cancellation and partial
publication rollback. The new generic compiled C `arrival_triplet` record
preserves three scalar words: the stack pointer value, stack limit and two
signed argument counts. The existing two-word record and interfaces keep
their layouts. The original Linux function runs once after the same input
selects the newly published version; error returns also complete once.

[Analysis and nineteen CSVs](../../../experiments/rt-component-runtime/binprm-arrivals-analysis.md) retain six passing
separate native/eBPF KVM guests, eight complete conserved inputs per primary
guest, and both preceding exec-layout and wheel recovery regressions. The
three initial host preparations failed because the old static libbpf experiments
had been retired. The runner now uses the selected image's library and
records its actual input. All four source-provider/component executables
remain unchanged; the compiled manager's admission is measured separately.
Live Linux exec routing remains open, with five privately exercised originals
and zero live replacements.

```sh
python3 experiments/rt-component-runtime/run_time.py --binprm --arrivals --wheel-unit results/rt-binprm-component-20261013-01/source-input.bc.gz --out results/rt-binprm-arrivals-new
```

## Retry rejected exec replacement loads

`run_time.py --binprm --load-failure` submits a rejected replacement while
an old source call runs and a complete input waits. The existing compiled C
loader retains the old code, both owned layouts, registrations and the whole
input without consuming a handle. Restoring the original instruction permits
valid retry, migration, cancellation recovery and joint publication. Both
success and source error returns then consume their accepted input once.

[Analysis and nineteen CSVs](../../../experiments/rt-component-runtime/binprm-load-failure-analysis.md) retain six passing
separate native/eBPF KVM guests and 78 comparisons, including all raw verifier
rejections and both complete preceding regressions. All five admitted
runtime/source/component executable sections are unchanged. This extends the
runtime test using the existing C loader; live Linux exec routing and
prepared-candidate withdrawal remain open.

```sh
python3 experiments/rt-component-runtime/run_time.py --binprm --load-failure --wheel-unit results/rt-binprm-component-20261013-01/source-input.bc.gz --out results/rt-binprm-load-failure-new
```

## Withdraw an admitted exec candidate

`run_time.py --binprm --prepared-abort` discards an admitted, unpublished
candidate while the old source call remains active. Existing compiled C
closes only the candidate and reopens the old entries; pending input can
reserve the old registration and defer before execution. A fresh load can
reuse the descriptor number, while the discarded handle still refuses to
close it. Delayed old reopen commands after publication and source completion
preserve the new version and completed input.

[Analysis and twenty-one CSVs](../../../experiments/rt-component-runtime/binprm-prepared-abort-analysis.md) retain six
passing separate native/eBPF KVM guests and 75 comparisons, including eight
withdrawals per primary guest, sixteen observed descriptor reuses, and both
complete preceding regressions. All five admitted runtime/source/component
executable sections remain unchanged. This covers the private exec component;
live Linux caller routing and reference closure remain open.

```sh
python3 experiments/rt-component-runtime/run_time.py --binprm --prepared-abort --wheel-unit results/rt-binprm-component-20261013-01/source-input.bc.gz --out results/rt-binprm-prepared-abort-new
```

## Migrate three live exec records together

`run_time.py --binprm --binprm-objects` uses three independently updated
records of the same owned type. The compiled C owner requires all three
BTF-generated copies before publishing their users. Cancellation after one
copy retains every old record; a reference refusal in the third record after
two copies also blocks publication. Retry copies current old-source progress
on every record and rolls back partial registration publication.

[Analysis and twenty-four CSVs](../../../experiments/rt-component-runtime/binprm-objects-analysis.md) retain six passing
separate native/eBPF KVM guests and 75 comparisons, 208 original source calls
per primary guest, and complete preceding exec and wheel regressions. Both
original Linux provider executables remain unchanged. The three roots and
two entry users form a supplied private inventory; general Linux object and
caller discovery and live exec routing remain open.

```sh
python3 experiments/rt-component-runtime/run_time.py --binprm --binprm-objects --wheel-unit results/rt-binprm-component-20261013-01/source-input.bc.gz --out results/rt-binprm-objects-new
```

## BusyBox ChaCha group: loading and in-flight switching

The next group is `chacha_block_generic` and `chacha_permute`, both executed
in the BusyBox trace and admitted in WK's completed worklist. One BPF object
contains both Linux bodies as direct subprograms of a checked entry. Compiled
C loads and selects each version, retains the 64-byte state, drains held
requests, publishes both entry registrations and reverses partial publication.
The entry captures its validated round count once for both source calls.

[Analysis](../../../experiments/rt-component-runtime/chacha-group-analysis.md) and adjacent `chacha-group-*.csv` tables
retain separate native/eBPF KVM execution, the two initial host failures and
two real verifier-limit failures. Complete output blocks, counter wrap,
partial progress and owner/ledger histories are compared. This exercises a
private group under BusyBox work; live Linux routing, the group's changed
layout and WK's pending open-boundary total remain open.

```sh
python3 experiments/rt-component-runtime/run_chacha.py --out results/NEW-RUN
python3 experiments/rt-component-runtime/extract_chacha.py --run results/NEW-RUN --failed results/rt-chacha-group-20261014-01
```

## ChaCha owned-container layout and rollback

`run_chacha.py --layout` changes the owned container from 64 to 72 bytes,
placing its unchanged Linux state behind an eight-byte reserved prefix. The
existing BTF generator emits both copies and refuses a nonzero reverse prefix.
Compiled C drains the entire two-block request, copies current state, and
publishes both entry registrations with the new layout. Cancellation and a
failed second registration preserve the active graph and completed source work.

[Analysis and nineteen CSVs](../../../experiments/rt-component-runtime/chacha-layout-analysis.md) retain four passing KVM
guests: 152 requests and eight layout switches per layout guest, plus the
unchanged preceding-switch regression. Native/eBPF output and complete state
histories match. The original Linux type/body layouts stay unchanged; real
Linux object discovery and live routing remain open.

```sh
python3 experiments/rt-component-runtime/run_chacha.py --layout --out results/NEW-LAYOUT
python3 experiments/rt-component-runtime/run_chacha.py --out results/NEW-REGRESSION
python3 experiments/rt-component-runtime/extract_chacha_layout.py --run results/NEW-LAYOUT --regression results/NEW-REGRESSION
```

## BusyBox segmented callback-list group

`run_segcblist.py` loads and replaces Linux's `rcu_segcblist_advance` and
`rcu_segcblist_accelerate` together. Their real list pointers, segment counts
and sequence numbers stay in one owned storage map through nine admitted
program loads. An old request pauses between the members; compiled C drains
it before publishing both entry registrations and reverses partial publication.

[Analysis and eighteen CSVs](../../../experiments/rt-component-runtime/segcblist-group-analysis.md) retain the separate
native/eBPF KVM comparison: 144 requests, eight switches, eight held calls,
eight registration rollbacks and zero failures per guest. Two real rejected
loads exposed lost independent read-helper contracts during internalization;
the C++ context packager preserves those global readers while retaining the
Linux members as static subprograms. All source bodies remain complete.
Private list execution is measured; live RCU routing, callback effects and
RCU layout migration remain open, with no new WK open-boundary credit.

```sh
python3 experiments/rt-component-runtime/run_segcblist.py --out results/NEW-RUN
python3 experiments/rt-component-runtime/extract_segcblist.py --run results/NEW-RUN
```

The successful runner archives and removes its expanded `work/` directory;
the host regression `tools/componentizer/component_link/test_context_object.py`
accepts `--tool /path/to/context`, using the tool retained inside that archive.

## Segmented callback-list layout with pointer rebasing

`run_segcblist.py --layout` changes the owned record from 416 to 424 bytes.
The C++ BTF generator migrates 39 scalar and 21 pointer fields, rebinding
head, next and tail links to corresponding destination subobjects. Every
unsupported reference refuses before stores. Compiled C drains the whole
request, migrates the one supplied graph and publishes both entry registrations
with the new layout. Cancellation retains old progress; failed publication
reverses its first registration update.

[Analysis and twenty-two CSVs](../../../experiments/rt-component-runtime/segcblist-layout-analysis.md) record four passing
KVM guests, including the unchanged preceding-switch pair. Each layout guest
passes 152 requests, eight switches, eight external-reference refusals, four
reverse-default refusals and eight registration rollbacks. Live Linux routing,
RCU callback effects and general object/reference discovery remain open.

```sh
python3 experiments/rt-component-runtime/run_segcblist.py --layout --out results/NEW-LAYOUT
python3 experiments/rt-component-runtime/run_segcblist.py --out results/NEW-REGRESSION
python3 experiments/rt-component-runtime/extract_segcblist_layout.py --run results/NEW-LAYOUT --regression results/NEW-REGRESSION
```

## BusyBox fair-scheduler group

`run_fair.py` loads and replaces Linux's `avg_vruntime` and
`vruntime_eligible` together on retained runqueue and scheduling-entity state.
Both original bodies remain direct subprogram calls. A held request pauses
between them; compiled C drains it before publishing both entry registrations
and reverses a failed second registration.

[Analysis and CSVs](../../../experiments/rt-component-runtime/fair-group-analysis.md) record selection, separate-object
BTF contracts, type-model repair and the separate native/eBPF KVM comparison.
The current entity is a real stored pointer; the output copy normalizes only
its address. Private execution is measured; live scheduler routing and general
object/user discovery remain open.

```sh
python3 experiments/rt-component-runtime/run_fair.py --out results/NEW-RUN
python3 experiments/rt-component-runtime/extract_fair.py --run results/NEW-RUN
```

## Fair-scheduler owned-record migration

`run_fair.py --layout` moves the runqueue/entity state from a 640-byte record
into a 704-byte record with a reserved field. The BTF-generated migration
rebases the real current-entity pointer after both functions quiesce. Compiled
C publishes code, both entry registrations and layout in one epoch, retaining
old progress through cancellation and partial-publication rollback.

[Analysis and twenty-two CSVs](../../../experiments/rt-component-runtime/fair-layout-analysis.md) retain four passing KVM
guests: the separate native/eBPF layout pair and unchanged preceding-switch
regression. Each layout guest passes 152 requests, 24 copies, eight external
reference refusals, four reverse-default refusals and eight registration
rollbacks. Live scheduler routing and complete user/reference discovery remain
open; both allocations remain resident.

```sh
python3 experiments/rt-component-runtime/run_fair.py --layout --out results/NEW-LAYOUT
python3 experiments/rt-component-runtime/run_fair.py --out results/NEW-REGRESSION
python3 experiments/rt-component-runtime/extract_fair_layout.py --run results/NEW-LAYOUT --regression results/NEW-REGRESSION
```

## BusyBox high-resolution timer selection group

`run_hrtimer.py` replaces `hrtimer_update_next_event` and
`__hrtimer_get_next_event` with their complete `hrtimer_bases_first` dependency.
Real timer/queue pointers and expiry state remain in one owned map. Compiled C
drains an old two-entry request and publishes both routes together, reversing
partial registration failure.

[Analysis and nineteen CSVs](../../../experiments/rt-component-runtime/hrtimer-group-analysis.md) retain 144 requests,
eight switches, eight held calls and eight registration rollbacks per separate
native/eBPF KVM guest, with zero failures. Four unsuccessful KVM attempts expose
loop progress, pointer instruction selection and diagnostic log capacity; all
remain recorded. Existing source bitmap progress and scalar outlining combine
with a late C++ pointer-choice repair. Live timer routing and source callback
effects remain open; only private component state is switched.

```sh
python3 experiments/rt-component-runtime/run_hrtimer.py --out results/NEW-RUN
python3 experiments/rt-component-runtime/extract_hrtimer.py --run results/NEW-RUN
```

## High-resolution timer owned-record migration

`run_hrtimer.py --layout` moves the CPU/eight-timer owned record from 1,664
to 1,728 bytes. BTF-generated C checks and rebases 85 pointer fields, preserves
sixteen const fields without writes, and transfers numeric union storage.
All validation precedes small typed copy subprograms. Existing compiled C
quiesces the two entries and publishes their code/layout together or reverses
a failed partial registration.

[Analysis and twenty-four CSVs](../../../experiments/rt-component-runtime/hrtimer-layout-analysis.md) retain paired KVM
execution: 152 requests, eight layout switches, 24 copies, eight cancellations,
eight publication rollbacks and zero failures per guest. Complete normalized
state is independently reconstructed. The manager admits at 63,249 processed
instructions with unchanged limits. Failed compilation, load and diagnostic
attempts remain recorded. This covers private timer state; live timer routing,
callbacks, alias discovery and storage reclamation remain open.

```sh
python3 experiments/rt-component-runtime/run_hrtimer.py --layout --out results/NEW-RUN
python3 experiments/rt-component-runtime/extract_hrtimer_layout.py --run results/NEW-RUN
```

## BusyBox scheduler placement and shared settings

`run_placement.py` groups `place_entity`, `avg_vruntime` and
`vruntime_eligible`, all admitted with closure in WK's open-boundary result.
Their complete source bodies operate on one retained private runqueue/entity
record. Both original mutable setting globals also retain their allocations
and values while code changes. C++ publication metadata checks actual ELF data
section fields and layouts before the existing compiled C runtime selects a
replacement.

[Analysis and twenty-one CSVs](../../../experiments/rt-component-runtime/placement-group-analysis.md) retain the observed
eight-switch settings reset and its repair. Final separate native/eBPF KVM
matches 144 requests, eight held calls and eight registration rollbacks, with
zero failures. Four writable map IDs survive all nine loads. Original source
verifier work is 3,637/3,503 instructions; limits stay unchanged. This adds one
private BusyBox original, bringing the total to fourteen; live routing stays zero.

```sh
python3 experiments/rt-component-runtime/run_placement.py --out results/NEW-RUN
python3 experiments/rt-component-runtime/extract_placement.py --run results/NEW-RUN
```

## Scheduler placement owned-record migration

`run_placement.py --layout` moves the placement record from 1,216 to 1,280
bytes while retaining both original scheduler-setting allocations. BTF generates
the typed copy and pointer rebasing; compiled C drains the supplied entries,
publishes code and layout together, and reverses a failed registration update.

[Analysis and twenty-five CSVs](../../../experiments/rt-component-runtime/placement-layout-analysis.md) retain separate
native/eBPF KVM execution: 152 requests, eight layout switches, 24 copies, eight
cancellations, eight publication rollbacks and zero failures per guest. Complete
state and cumulative settings match. Two additional code-only KVM guests retain
all five prior executable outputs and four complete histories. Live scheduler
routing, complete Linux user/alias discovery and storage reclamation remain open.

```sh
python3 experiments/rt-component-runtime/run_placement.py --layout --out results/NEW-LAYOUT
python3 experiments/rt-component-runtime/run_placement.py --out results/NEW-REGRESSION
python3 experiments/rt-component-runtime/extract_placement_layout.py \
  --run results/NEW-LAYOUT --regression results/NEW-REGRESSION
```

## BusyBox inode classification and process deletion

`run_dentry.py` groups `d_flags_for_inode` with `pid_delete_dentry`, both
admitted with closure in WK's open-boundary table. Source contracts are checked
before shared ABI lowering; callers and callees then agree on packed address
arguments. The existing compiled eBPF runtime stays on its verified recipe.

[Analysis and twenty-four CSVs](../../../experiments/rt-component-runtime/dentry-group-analysis.md) retain separate native
and compiled KVM execution: 144 requests, eight held calls, eight switches,
eight publication rollbacks and zero failures per guest. A verified but wrongly
bound earlier version made 68 incorrect deletion decisions; the generic import
check now rejects its incompatible argument role. Enum declarations and BPF
unwind metadata also receive generic repairs. Two placement regression guests
pass unchanged. Private BusyBox originals reach sixteen; live routing remains
zero, and this new group's layout migration remains open.

```sh
python3 experiments/rt-component-runtime/run_dentry.py --out results/NEW-RUN
python3 experiments/rt-component-runtime/run_placement.py --out results/NEW-PLACEMENT-REGRESSION
python3 experiments/rt-component-runtime/extract_dentry.py \
  --run results/NEW-RUN --regression results/NEW-PLACEMENT-REGRESSION
```


## Inode/dentry owned layout, October 14

[Analysis](../../../experiments/rt-component-runtime/dentry-layout-analysis.md) and the `dentry-layout-*.csv` extracts
record migration of the same two BusyBox-path originals from a 1280-byte owned
record to 1344 bytes, with state shifted 64 bytes. Separate native/eBPF KVM
matches 152 requests, 304 original calls, eight layout switches, 24 copies,
eight cancellations and eight registration rollbacks, with zero failures.
The BTF generator checks empty pointer unions and immutable views before any
writes; populated unions and outside references refuse. The original source
subprogram bytes stay unchanged. A separate code-only KVM regression matches
the preceding complete histories and objects. Private coverage stays sixteen
originals; live Linux routes replaced stays zero.

```sh
python3 experiments/rt-component-runtime/run_dentry.py --layout --out results/NEW-LAYOUT
python3 experiments/rt-component-runtime/run_dentry.py --out results/NEW-REGRESSION
python3 experiments/rt-component-runtime/extract_dentry_layout.py --run results/NEW-LAYOUT --regression results/NEW-REGRESSION
```

The extractor also checks the retained log-capacity and older-generator
counterexamples recorded in the analysis. The final generic anonymous-storage
repair emits the same dentry C and plan as the passing KVM inputs; supplementary
host checks retain that comparison. No new native import or KOperation.


## VMA merge policy and accounting, October 14

[Analysis](../../../experiments/rt-component-runtime/vma-group-analysis.md) and the `vma-group-*.csv` extracts cover
`vm_stat_account`, `can_vma_merge_left`, `can_vma_merge_right` and
`is_mergeable_anon_vma`, all admitted in WK's open-boundary BusyBox cohort.
Separate native/eBPF KVM matches 144 requests, 720 direct calls, eight held
calls, eight switches and eight registration rollbacks with zero failures.
Twenty-six checks reconstruct every normalized byte of the 2944-byte graph
and compare all accounting classes, sixteen patterns and ten cross-side
anonymous-memory incompatibilities. The preceding dentry regression preserves
all executable sections and complete histories. Source flexible bounds and
zero-sized C records stay faithful through header generation and C++ test
observation. Private coverage rises to twenty originals; live routing stays zero.

```sh
python3 experiments/rt-component-runtime/run_vma.py --out results/NEW-VMA
python3 experiments/rt-component-runtime/run_dentry.py --out results/NEW-DENTRY-REGRESSION
python3 experiments/rt-component-runtime/extract_vma.py --run results/NEW-VMA --regression results/NEW-DENTRY-REGRESSION
```

No new native boundary or KOperation; complete live route/user/reference
inventory, source effects and this group's layout migration remain open.

### VMA layout migration

The same four VMA/accounting originals now switch between2944/3008-byte owned
containers. The C++ BTF generator preserves typed graph references, named
bitfields and complete numeric union storage; the compiled C runtime drains
users, migrates current state, publishes both entries with the layout, and
rolls back failed publication. Separate native/eBPF KVM matches152 requests,
760 direct calls,24 copies and eight cancellation/rollback cycles per guest,
with zero failures. A fresh switching-only regression preserves the preceding
histories and executable objects. This remains twenty private BusyBox-path
originals and zero live Linux routes replaced.
[Analysis and44 CSVs](../../../experiments/rt-component-runtime/vma-layout-analysis.md) include29 checks and the real
admission/timing limits.

```sh
python3 experiments/rt-component-runtime/run_vma.py --layout --out results/NEW-LAYOUT
python3 experiments/rt-component-runtime/run_vma.py --out results/NEW-REGRESSION
python3 experiments/rt-component-runtime/extract_vma_layout.py \
  --run results/NEW-LAYOUT --regression results/NEW-REGRESSION
```

### VMA recheck on the newer verifier

The VMA runner now selects WK's published generic-checker image `215e4ffe8`.
Four fresh native/compiled KVM guests repeat layout migration and the preceding
switching-only regression. All41 comparisons pass, including unchanged executable
sections, contracts and complete normalized layout histories. The full compiled
layout runtime still admits at156,782 processed instructions under unchanged
limits. [Analysis and eight CSVs](../../../experiments/rt-component-runtime/vma-strict-analysis.md) retain current image,
admission, execution and timing evidence. Four private BusyBox originals are
rechecked; sixteen of the earlier twenty await recheck, and live Linux routes
replaced remain zero. Use `extract_vma_strict.py` after the two runner commands
above to reproduce this comparison.

### Load averages with original shared globals

[Analysis and 28 CSVs](../../../experiments/rt-component-runtime/loadavg-group-analysis.md) cover a new two-function
group, `calc_global_load` and `calc_global_load_tick`. Separate native/compiled
KVM matches 144 requests, 432 direct calls, eight switches and eight registration
rollbacks per guest. All 26 checks pass, including every byte of the private
3072-byte runqueue container and all six original global values. All four
mutable maps persist across nine loads. Compiled publication median is
6.742 µs; ordinary three-call transport median is 2.870 µs, without an isolated
overhead claim. The retained-input VMA regression preserves preceding histories
and executable objects.

An earlier native/eBPF pair agreed with each other but lost the original
clock initializer. The independent model caught it. Group selection now
preserves strong original globals and BTF-generated declarations supply no
replacement definitions; a negative link control rejects their absence.
Twenty-two private originals have historical switching evidence, six on the
current checker; live Linux routes replaced remain zero.

```sh
python3 experiments/rt-component-runtime/run_loadavg.py \
  --source-group results/rt-loadavg-selection-20261014-01/source-complete.bc.gz \
  --native-group results/rt-loadavg-selection-20261014-01/native-complete.bc.gz \
  --out results/NEW-LOADAVG
python3 experiments/rt-component-runtime/run_vma.py \
  --provider-run results/rt-vma-strict-20261014-01 --out results/NEW-VMA-REGRESSION
python3 experiments/rt-component-runtime/extract_loadavg.py \
  --run results/NEW-LOADAVG --regression results/NEW-VMA-REGRESSION
```

`run_vma.py --provider-run` restores the already-selected compressed inputs
when WK's prepared image has been retired. Without an explicit provider, the
runner selects that retained strict-checker provider if the prepared image is
absent. This changes input availability; the regression retains identical
component and manager executable sections. Live user routing, source effect
inventory and this new group's layout migration remain open.

### Load-average layout migration

The two-function group now migrates its owned enclosing record from 3072 to
3136 bytes and back, while original globals remain shared. The C++ BTF
generator shares large typed pointer target sets and emits scalar-returning
global checks/stores; this fixes actual LLVM stack/branch failures and two
verifier-limit rejections without changing budgets or the migration domain.
The complete compiled runtime admits at 422228 processed instructions.

Final separate native/eBPF KVM matches 152 requests, 456 calls, 24 copies,
eight cancellations and eight registration rollbacks per guest. All 33 checks
pass, including complete state reconstruction, unchanged preceding generated
VMA/dentry migrations and an unchanged code-only KVM regression. Compiled
publication median is 13.956 µs, final copy 49.941 µs and final closed interval
1129.842 µs; these include test transport and recovery. Historical private
coverage remains 22 originals, six on the current checker, with zero live
Linux routes replaced. [Analysis and 51 CSVs](../../../experiments/rt-component-runtime/loadavg-layout-analysis.md)
retain failures, logging correction, actual scope and reproduction commands.
Use `run_loadavg.py --layout`, then a code-only run and
`extract_loadavg_layout.py` with the same retained selected inputs above.

### Signal-pending and child-wait component

`recalc_sigpending_tsk` and `pid_child_should_wake`, both admitted in WK's
current open-boundary table, now switch together over a 5952-byte private
owned graph. Separate native/eBPF KVM matches 144 requests, 432 source calls,
eight held calls, eight switches, eight publication rollbacks and 49 expected
refusals per guest. Twenty comparisons reconstruct all owned bytes and cover
sticky signal flags, blocked masks and all five PID selector kinds.

A strict import refusal exposed a lost zero-width bitfield separator in the
BTF-generated header. C++ generation now retains the original allocation-word
boundary from source types; old and deliberately broken declarations still
refuse. Preceding VMA/load-average headers and the compiled runtime's executable
sections remain unchanged. Compiled publication transport median is 6.905 µs;
ordinary three-call request median is 2.595 µs, including test transport.
Current-checker private coverage reaches eight originals, historical coverage
24, with zero live Linux routes replaced. [Analysis and 29 CSVs](../../../experiments/rt-component-runtime/signal-group-analysis.md)
retain scope, failed attempts and reproduction. Use `run_signal.py` and
`extract_signal.py`; this new group's layout migration remains open.

### Signal and child-wait layout migration

The component's owned enclosing record now migrates from 5952 to 6016 bytes
and back, preserving live task-parent, PID and child-wait references. The C++
BTF generator supports closed owned void/RCU references while retaining actual
field qualifications and refusing external references. Bounded validation and
copying phases fix a measured 704-byte combined-stack rejection; the complete
compiled runtime admits at 342980 processed instructions without budget changes.

Separate native/eBPF KVM matches 152 requests, 456 original calls, 24 copies,
eight cancellations, eight switches, eight rollbacks and 133 expected refusals
per guest. All 35 comparisons pass, including full state reconstruction and a
fresh, unchanged code-only KVM regression. Compiled publication median is
34.960 µs and final copy 85.195 µs, including transport. Default load-average,
VMA and dentry migrations stay byte-identical. Coverage remains eight current
checker private originals and zero live Linux routes replaced.
[Analysis and 56 CSVs](../../../experiments/rt-component-runtime/signal-layout-analysis.md) retain failures and scope.
Use `run_signal.py --layout`, then a code-only run and `extract_signal_layout.py`.


### VMA page-protection component

`vma_set_page_prot` and `vma_wants_writenotify` now switch as one object with
their closed `vma_fs_can_writeback` helper over an owned 3328-byte VMA/file/
mapping/backing graph. Separate native/eBPF KVM alongside BusyBox matches
144 requests, 432 direct original calls, eight held-call switches, eight
publication rollbacks and 49 expected refusals with zero failures per guest.
All 19 comparisons pass, including reconstruction of every owned byte,
original global initializers, true/false direct predicates and nested write
notification. Each load checks both original roots independently.

The runtime's executable sections remain unchanged. Compiled publication
transport median is 7.160 µs; ordinary three-call transport is 3.345 µs with
substantial variation. This supplies private component execution: current
checker private coverage is ten originals, while live Linux routes replaced
remain zero. Non-NULL operations callbacks and this group's layout migration
remain open. [Analysis and 27 CSVs](../../../experiments/rt-component-runtime/protection-group-analysis.md) retain exact
scope, selected inputs, the incomplete-helper and fixture failures, and the
initial coverage gap.

```sh
python3 experiments/rt-component-runtime/run_protection.py --out results/NEW-PROTECTION
python3 experiments/rt-component-runtime/extract_protection.py --run results/NEW-PROTECTION
```


### VMA page-protection layout migration

The component now migrates its owned record from 3328 to 3392 bytes and back.
A native counterexample caught a const union view hiding Linux's complete
mutable VMA flags member. The C++ BTF generator now copies through that real
writable member while retaining equality checks for genuinely const storage;
all 195 pointer target sets remain unchanged. A separate archive-reader fix
keeps root build files distinct from same-named diagnostic files.

Separate native/eBPF KVM alongside BusyBox matches 152 requests, 456 direct
calls, 24 copies, eight cancellations, eight switches, eight publication
rollbacks and 133 expected refusals with zero failures per guest. All 34
comparisons pass, including full state reconstruction and an unchanged fresh
code-only regression. The complete compiled runtime verifies at 228674
processed instructions. Compiled publication transport median is 36.585 µs
and final copy 76.285 µs, with substantial transport and clock variation.
[Analysis and 53 CSVs](../../../experiments/rt-component-runtime/protection-layout-analysis.md) retain failures and scope.
Use `run_protection.py --layout`, then a code-only run and
`extract_protection_layout.py --run ... --regression ...`. Live Linux routes
replaced remain zero; general users, aliases, callbacks and locking remain open.


### File lifetime component

`init_file` and `__file_ref_put` now switch together with their closed repair
helper over576 owned file/credential bytes. Separate native/eBPF KVM alongside
BusyBox matches144 requests,432 direct original calls, eight held-call switches,
eight publication rollbacks and49 expected refusals with zero failures per guest.
All24 comparisons pass, including full byte reconstruction and a fresh unchanged
page-protection regression. Both original roots check independently; the complete
component verifies at670 processed instructions and the unchanged runtime at4990.

The C++ binder now handles an erased integer result only when every direct caller
discards it, retaining the complete source and argument ABI checks. A real
zero-instruction load refusal also corrects this runner's operation binding to
use the execution image's BTF. No new KOperation or verifier change is added.
Compiled publication transport median is6.786 µs and ordinary three-call
transport2.996 µs, with large variation and no isolated overhead claim.
[Analysis and31 CSVs](../../../experiments/rt-component-runtime/fileref-group-analysis.md) retain failures and exact scope.
Private current-checker originals are twelve; live Linux routes replaced remain
zero. Layout migration and real caller routing are next.

```sh
python3 experiments/rt-component-runtime/run_fileref.py --out results/NEW-FILEREF
python3 experiments/rt-component-runtime/run_protection.py --out results/NEW-FILEREF-REGRESSION
python3 experiments/rt-component-runtime/extract_fileref.py --run results/NEW-FILEREF --regression results/NEW-FILEREF-REGRESSION
```


### File-reference record layout migration

The component now migrates a live192-byte reference record into its 256-byte
replacement and back, keeping 576 file/credential bytes stable. The existing
BTF generator preserves the counter and rebases four typed aliases; no active
credential union is reinterpreted. Original Linux types and bodies stay unchanged.

Separate native/eBPF KVM alongside BusyBox matches 152 requests,456 original
calls, 24 copies, eight cancellations, eight switches, eight publication
rollbacks and 133 expected refusals with zero failures per guest. All35
comparisons pass, including full768-byte reconstruction and an unchanged
fresh code-only regression. An independently verified observer detects eight
stale alias sets that still normalize equal, across72 probes per guest.
The complete runtime verifies at 8679 processed instructions; no compiler,
kernel/verifier, native binding or KOperation is added.

[Analysis and55 CSVs](../../../experiments/rt-component-runtime/fileref-layout-analysis.md) retain the host refusal,
first passing pair and final observer counterexample. Final compiled publication
transport median is34.370µs and final copy35.580µs, with substantial variation
across unchanged executable objects; no isolated overhead claim. Live Linux
routes replaced remain zero; real BusyBox caller routing is next.

```sh
python3 experiments/rt-component-runtime/run_fileref.py --layout --out results/NEW-FILEREF-LAYOUT
python3 experiments/rt-component-runtime/run_fileref.py --out results/NEW-FILEREF-REGRESSION
python3 experiments/rt-component-runtime/extract_fileref_layout.py --run results/NEW-FILEREF-LAYOUT --regression results/NEW-FILEREF-REGRESSION
```

The [first real BusyBox entry](rseq-entry/README.md), with
[analysis and seven CSVs](rseq-entry/analysis.md), connects original
`__x64_sys_rseq` to65 actual BusyBox startup calls plus64 explicit calls through
Linux's existing tracing attachment. Compiled C owns load, registration and its
inverse; a separate-native KVM oracle matches all outputs. Both missing and
wrong attachment contexts refuse. The separately compiled original subprogram
is retained as a direct call; a generic linker repair supplies zero only for a
proved unused physical argument while preserving complete source types.
This special interface requires every source return to be nonzero and fit the
tracing result ABI; it does not route the private file-reference objects into
Linux or establish a stateful two-version switch. The previous layout result
and all broader switching obligations retain their stated scope.

The [real-entry switching step](rseq-entry/switch-README.md) adds a second
compiled version of that same original. Eight KVM switches publish new calls
while an old callback is held, and return after its release and grace periods.
Compiled C commits its epoch after quiescence; forty refused updates retain
the binding. Separate native Linux matches512 explicit cases and eight BusyBox
workloads. [Analysis and twelve CSVs](rseq-entry/switch-analysis.md) distinguish
2.052 ms median observed publication from258.813 ms synchronous return and
retain the fresh earlier-loading regression. L1 adds generic non-sleepable
tracing-link update through the existing syscall BPF helper, with no verifier
change or new KOperation. This remains one stateless original; stateful
BusyBox groups, source effect integration, all-user migration and physical
reclamation remain open.

The [real-entry registration inverse](rseq-entry/remove-README.md) now stops
new callbacks independently of link-descriptor lifetime and waits for old
callbacks before compiled C closes its descriptor. Eight held removals and
eight monotonic-epoch rebindings retain version markers; stale inverses refuse
and retained descriptors cannot reactivate detached links. Separate native/eBPF
KVM matches1,024 explicit cases and16 BusyBox workloads, with130 checks,
including the complete preceding-switch replay and unchanged source executables.
[Analysis/eighteen CSVs](rseq-entry/remove-analysis.md) distinguish1.040 ms
median observed entry removal from249.686 ms full inverse completion. The
preceding image's-22 refusal retains BOUND epoch9. The actual loader rejects
inode return modification; stateful filesystem groups remain the routing
frontier, with that check and zero-return source semantics preserved. No
new KOperation, verifier change or whole-image eBPF batch is added.

The [BusyBox filesystem group](../../../experiments/rt-component-runtime/native-entry/README.md) now replaces three
actual operations-table callbacks in one object per version, including a live
file-mode write. Compiled C publishes and reverses the three-entry set; eight
switches start with old calls in flight and eight partial refusals restore
bindings. Separate KVM matches256 file cases and eight BusyBox workloads;
48 checks and the earlier130-check entry-inverse regression pass.
[Analysis/CSVs](../../../experiments/rt-component-runtime/native-entry/analysis.md) record the generic exclusive typed
L1 body entry, preserved field-authority refusals and measured ordinary-call
cost. Publication is per root with unchanged layouts; general source effects,
all-user migration and physical freeing remain open.

The [filesystem registration lifecycle](../../../experiments/rt-component-runtime/native-entry/lifecycle-README.md) now
removes the actual three-entry group in reverse order using a retained compiled
cursor, then reactivates prepared compatible entries. Nine group removals,
eight reactivations/eight partial-bind reversals and eight retained open files
pass. Separate KVM matches512 file cases and24 BusyBox outputs with119
extracted checks. Absent windows stay native and receive no compiled credit;
all-user layout ownership and general source effect discovery remain open.

The [BusyBox setup group](../../../experiments/rt-component-runtime/native-entry/setup-README.md) adds original
`d_op_flags` and `vm_stat_account` execution in both versions. Eight held
switches/eight reversals,256 file cases,256 type cases and eight BusyBox
outputs match separate native KVM. BusyBox-attributed counters are positive
for both originals/versions, and live total_vm updates read back correctly.
The earlier filesystem lifecycle freshly passes119 checks. The actual inode
classifier candidate retains its nullable-pointer rejection; layouts and
WK census remain unchanged.

The [BusyBox exec setup group](../../../experiments/rt-component-runtime/native-entry/exec-README.md) also replaces
original `bprm_stack_limits`, which writes the live argument-stack bound.
Eight old exec calls stay in their entered versions across publication.
Separate KVM matches256 exec results,256 file/type cases each and eight BusyBox
outputs;61 checks and a fresh48-check preceding setup regression pass. Source
E2BIG returns are exercised directly. Layouts and the runtime algorithms stay
unchanged; full migration and preparation remain open.

The [BusyBox scheduler pair](../../../experiments/rt-component-runtime/native-entry/sched-README.md) adds original
`avg_vruntime` and `vruntime_eligible` to the five-entry group. Both versions
execute on live run queues, with actual virtual-time writes and both
eligibility decisions. All68 checks and a fresh61-check exec regression pass
against separate native KVM. Scheduler call totals conserve after synchronous
removal; active observations may catch a call between entry and return.

The [BusyBox load-decay step](../../../experiments/rt-component-runtime/native-entry/load-README.md) adds original
`__accumulate_pelt_segments` to six published entries. Both versions execute
under BusyBox and match all512 recorded native scalar results each, with77
checks and a fresh68-check scheduler regression. An exit observer supplies
the native results without replacing its body. Layouts remain unchanged.

The [initial group-publication repair](../../../experiments/rt-component-runtime/native-entry/bootstrap-README.md) moves
the first binding sequence into the compiled activation journal. Real EMFILE
after one registration now reverses that prefix and permits a complete retry;
the previous group inverse refused its partially initialized set. All83 checks
and a fresh119-check filesystem lifecycle pass, with unchanged Linux bodies.

[Original VMA merge decisions](../../../experiments/rt-component-runtime/native-entry/merge-README.md) extends the BusyBox
group to eight published entries with a shared original helper. Real KVM
passes 88 checks and a fresh 83-check six-entry initialization regression;
source types and write authority retain their existing checks.

[Two simultaneous BusyBox components](../../../experiments/rt-component-runtime/native-entry/multi-README.md) publishes
eleven original entries through two independent compiled registration sets.
Separate native/eBPF KVM passes 138 checks and a fresh standalone regression
passes 88, including removal of one component while the other stays published.

[Candidate preparation cleanup](../../../experiments/rt-component-runtime/native-entry/prepare-README.md) applies a
compiled program journal to a real timer-entry verifier refusal while the
primary BusyBox component stays published. The refused timer remains outside
the replaceable set; separate buffer replay keeps its diagnostic scope.

[Actual per-CPU allocator replacement](../../../experiments/rt-component-runtime/native-entry/allocator-README.md) grows
simultaneous BusyBox replacement to twelve originals in three components.
Separate native/eBPF KVM passes181 checks, with eight allocator calls held
through switching and64 complete native-state replay matches.

The [BusyBox process-wait step](../../../experiments/rt-component-runtime/native-entry/wait-README.md) publishes thirteen originals in four independently switched components. Actual child waits exercise both predicate results, eight held switches, 256 matching native status/reaping cases and independent removal. The KVM pair passes 230 checks, with 181 fresh prior-mode checks; [analysis and 87 CSVs](../../../experiments/rt-component-runtime/native-entry/wait-analysis.md) retain the failed progress setups and corrected process/CPU roles.

[Resumable publication across four BusyBox components](../../../experiments/rt-component-runtime/native-entry/stepped-analysis.md)
retains targets, transaction tokens and failed prefixes in compiled C while
returning between entry updates. Separate native/compiled KVM passes 323
current checks and a fresh 230-check synchronous regression. All 116 paused
prefix workloads match native; the thirteen originals' executable sections
remain identical. Changed layouts and general source effects remain open.

[Cancellation and inverse re-entry](../../../experiments/rt-component-runtime/native-entry/recovery-analysis.md) passes
409 current KVM checks across the same four BusyBox components. Eight cancelled
prefixes recover, seven typed inverse refusals retain their cursor, and all
64 completed file writes/outputs match separate native Linux. The attempted
original zone-watermark entry rejects its unbounded index and receives no
replacement credit. Complete source effects and all-user migration stay open.

The [original BusyBox page-fault entry](../../../experiments/rt-component-runtime/native-entry/fault-analysis.md), with [reproduction](../../../experiments/rt-component-runtime/native-entry/fault-README.md), extends real replacement to fourteen Linux entries in five groups. Separate native/compiled KVM passes 293 current checks, including eight whole-call classifier switches, 96 address/result/signal matches, 256 retained page values and nine BusyBox outputs. Both versions run actual BusyBox faults and the inverse preserves the other four journals. A native Boolean observer initially misread upper register bits; its corrected width and raw return words retain the 32-case counterexample. The fresh preceding four-group cancellation run passes 409 checks. No new KOperation, kernel/compiler rule, native registration or whole-image batch.

The [native-import loading and cleanup step](../../../experiments/rt-component-runtime/native-entry/random-analysis.md), with [reproduction](../../../experiments/rt-component-runtime/native-entry/random-README.md), retains fourteen live originals in five BusyBox groups. Original randomize_page admits privately with its registered RNG dependency, but actual replacement entries refuse the L1 program-type filter. The compiled runtime preserves five publications and reverses both prepared descriptors after that real refusal. KVM passes 709 current checks, including 192 exact source/RNG relationships, and a fresh 293-check preceding pair. The C++ helper-section regression fails before the repair and passes after; no new native registration, kernel rule, KOperation or whole-image batch.

The [original signal compatibility hook](../../../experiments/rt-component-runtime/native-entry/sigabi-analysis.md), with [reproduction](../../../experiments/rt-component-runtime/native-entry/sigabi-README.md), brings real replacement to fifteen entries in six groups. The retained image uses Linux's weak empty hook; the new scope is a void-return entry inside the caller's signal lock. Separate KVM passes 352 current checks, including eight held switches and 32 exact signal-action/mask/restoration cases; a fresh preceding native-import/five-group pair passes 709. All five other journals and source modules stay intact. An unavailable promoted scheduler interface and a libc restorer-flag observation error remain raw; no kernel/compiler rule, native-set registration, KOperation or whole-image batch is added.

The [original tracefs callback](../../../experiments/rt-component-runtime/native-entry/tracefs-analysis.md), with [reproduction](../../../experiments/rt-component-runtime/native-entry/tracefs-README.md), brings replacement to sixteen Linux entries in seven groups. First-build separate native/compiled KVM passes 422 current checks and a fresh preceding six-group pair passes 352. Both versions handle ordinary and eventfs lookup contexts; eight held callbacks retain whole-call versions, 32 path/file results and all eight callback result/count prefixes match native, and an open file keeps its identity and value. The independent inverse stops both retired versions and preserves six journals. No new compiler/kernel rule, native-set registration, KOperation or whole-image batch; live all-user layout migration remains open.


## Named-function link/unlink command

On the existing L1-enabled kernel,the on-demand controller now exposes a
resident JSON-lines interface.
Use the same generated ready catalog as the batch linker: one row per function,
with `function`, `module`, `status: "emitted"`, `object` and `fields`. Paths refer
to files inside the running kernel's environment. This catalog locates candidates;
its status is not permission to run them. Every newly requested candidate is
loaded through the actual verifier on that running image, then the L1 linker
checks its native entry, prototype, storage contract and execution context.
No per-function adapter or command configuration is needed.

Build the controller and compiled manager through the existing builder:

```sh
python3 experiments/rt-live/entry_build.py --independent \
  --sites ready.json --sdk SDK --libbpf LIBBPF_A \
  --authority FIELD_AUTHORITY_O --authority-load FIELD_AUTHORITY_LOAD_O \
  --work BUILD --out BUILD_RECEIPTS
mkdir -p /output
BUILD/controller ready.json BUILD/function_entries.bpf.o commands - /output
```

Send one JSON object per line on standard input, or replace `-` with a command
file/FIFO. Read one JSON response per command on standard output. For example:

```json
{"op":"link","functions":["__x64_sys_munmap","__x64_sys_pause"]}
{"op":"status"}
{"op":"unlink","functions":["__x64_sys_pause"]}
{"op":"rollback"}
{"op":"link_all"}
```

`link_all` is the batch form of the same named interface; it offers every catalog
name to the same checks. Use the same `link`, `unlink`, `status` and
`rollback` commands from agent controllers. The older snapshot batch publisher uses the
same executable, authority loader, compiled manager, L1 binding primitives and
cold transition helper. [Scoped KVM evidence](../../../experiments/rt-live/link-interface-analysis.md)
also checks that older batch route. Per-process selection remains a later
extension of this command interface; existing task-view experiments are not
silently converted into global linking.

Each response reports every requested name's `reason`, `stage`, negative
`errno` and `applied` flag, plus this session's `active` names. Refusal classes
include `not_verified_current_image`, `missing_native_entry`, `entry_check`,
`execution_context` and `runtime_refusal`; the stage and raw errno remain visible.
Unknown catalog entries and unverified functions remain unchanged. Duplicate
requests are idempotent and reported separately. Unlinking an entry this session
does not own reports `not_owned`, without claiming another owner's binding is
native. Preflight checks all names before changes; eligible names may proceed
when other names refuse (`partial: true`).

A command is applied at the resident loop's next switch point. Independent
per-function journals allow arbitrary subsets to unlink. Each transition uses
Linux's synchronized entry patching and following stop-machine visibility point;
a multi-name command has multiple such points and is **not an atomic cutover**.
If a transition fails, its actual state is queried and the changed prefix is
reversed. `rollback` reverses the last successful state-changing command,
including an unlink, or retries pending recovery. `recovery_pending` and
`recovery_function` identify incomplete recovery; further changes refuse until
recovery completes. It restores code bindings, not effects of completed calls.
Existing Linux state layouts stay in place and published graphs remain retained
for suspended calls; stopping CPUs alone does not prove physical retirement.

Keep the controller alive while its bindings are wanted. EOF restores this
session's bindings and closes cold journals; a command file therefore describes
a complete bounded session. A pipe/FIFO or interactive standard input supports
ongoing decisions and intervening application work. This interface adds nothing
to ordinary calls beyond the existing direct entry jump. Whole-body speed and
per-call median/tail costs remain unmeasured in this step.


The common scoped runner can consume that same prepared catalog through this
resident interface, with an ordinary workload between each command:

```sh
python3 experiments/rt-live/ondemand_run.py --interface named \
  --snapshot ready.json --build-inputs runtime-inputs.json \
  --native-image IMAGE --image IMAGE --scheduler-load SCHEDULER_LOAD \
  --work BUILD --out results/RUN --retire-staging
```

`runtime-inputs.json` supplies the SDK, libbpf and field-authority objects used
by the common builder. Existing `ondemand_prepare.py` emits the candidate
catalog; each named request verifies it again on the actual running image.
The default session offers all catalog names, unlinks those names, then rolls
back the unlink and the original link. `--commands FILE` supplies another
JSON-lines name selection using the same public operations. The separate native
boot and every workload switch point must have identical output and successful
exit status. Replies retain every refusal; active sets are checked against
applied transitions and rollback history, with actual entry-byte readbacks.
`--sample-size N --count-only` enables the common removable observer without a
timing study. Preparation refusals, native-entry refusals, observed calls and
new admissions remain separate. Multi-name publication retains the interface's
multiple switch points described above. This adds no workstream-specific linker,
workload fixture or KVM transport; legacy streaming snapshots retain batch mode.

The generated batch replay marks rollback requests with the host receipt annotation
`allow_empty_history: true`. If every candidate refuses, no transition was
recorded, so the checked reply must retain the service's actual−ENOENT. After
any recorded transition rollback must still succeed; explicit rollback requests
remain strict. This changes neither the service nor its binding eligibility and
never counts an all-refused run as activation.

The cold entry binder accepts an independently verified untrusted void-address
input from an unqualified native pointer. This input has zero extent and
probe-only access; it grants no writable memory or object lifetime. Typed
outputs, qualified address spaces and additional preconditions keep their
normal checks.

The source command accepts optional `--background-workload` with the same
semantics as the named batch entry: ordinary traffic runs continuously on CPU1
in both matched guests,drains after the last command,andits exit status is
checked. Repeated `--workload-file` arguments install any application files that
script needs. This forwarding adds no per-function setup or call-path work.

Explicit source-version manifests retain their existing entries and IDs when
`--provider-refusals` adds configured-C providers. Supply `--native-build` and
`--source-tree` for those original bodies; relative source/build paths stay
bound to the original manifest. This requests compilation, not permission to
call the refused native function. The compiler, full verifier, source/ABI join
and execution-context checks remain mandatory. [Scoped manifest replay](../../../experiments/rt-live/manifest-providers-20261019-01-analysis.md).

Task sessions can keep one workload tree running while the service selects or
rolls back its own view:

```json
{"op":"spawn","argv":["/application","arguments"],"stdout":"/output/job.log","ready":true}
{"op":"job_status"}
{"op":"link","functions":["FUNCTION"],"candidates":{"FUNCTION":1}}
{"op":"rollback"}
{"op":"join"}
```

Use the candidate numbers returned by preflight; the example assumes candidate1
is already loaded. The command remains `python3 tools/rt.py run --plan PLAN.json
--work BUILD/run --out RESULTS/run`. `spawn` is task-scoped. Global sessions
refuse these background operations with `-EOPNOTSUPP`. An outstanding tree
makes another `exec` or `spawn` return `-EBUSY`, so the common descendant drain
cannot reap another workload's children. `join` waits for its leader and all
adopted descendants. EOF also drains before service cleanup; explicit join is
required for a successful exported command history.

Readiness is optional. A cooperating application using `ready:true` writes its
native-endian signed64-bit PID to `RT_WORKLOAD_READY_FD`, closes that descriptor
and removes the variable. The service checks the acknowledgement before
returning. Missing/malformed acknowledgements fail, cancel the owned process
group and drain it; the handshake times out after10 seconds. `job_status`
reports the owned leader's liveness without reaping it and records a cold
CLOCK_MONOTONIC_RAW check time. These are workload-control operations, with
nothing added to ordinary component calls.

With the existing removable count observer configured, either scope also accepts
`{"op":"status","counts":true}`. Its reply adds `counts`, containing the current
`function`, numeric resident `version` and cumulative `calls` for every attached
counter. Reads do not reset counters or change selection/history. They are
sequential reads, not an atomic snapshot or a quiescence detector; bracket a
workload's explicit idle boundary to attribute a delta. Before counters exist,
the request returns `-EOPNOTSUPP`; `counts:false` keeps ordinary status behavior.
The [held-writer controller unlink](../../../experiments/rt-live/memory-retirement-20261019-01-analysis.md)
uses this command to witness calls after both controller bindings and history
are empty. These instrumented observations supply no per-call timing claim.

Task sessions can release unused loaded candidates through the same command:

```json
{"op":"retire","functions":["FUNCTION_A","FUNCTION_B"]}
{"op":"status","lifetimes":true,"lifetime_wait_ms":5000}
```

`retire` checks the entire name list before dropping any reference. A candidate
needed by the controller's current selection or rollback history refuses with
`candidate_in_use`; the complete request returns `-ECANCELED` without releasing
another member. Pending selection recovery also blocks retirement. Successful
retirement closes the service's candidate descriptors and removable probes.
Running tasks retain their own immutable view leases. Retired resident handles
are tombstones: `link` cannot reuse them, and a fresh catalogue load receives
new handles and the ordinary current-image verification. Retirement creates no
rollback entry; existing binding rollback is preserved by its refusal check.
Global entry retirement returns `-EOPNOTSUPP`: this task-lease operation does
not establish arbitrary global-frame quiescence.

For an instrumented control, `keep_observer:true` retains the existing probes
after candidate retirement. A second ordinary `retire` detaches them; the reply
reports `retired` candidates and `detached_observers` separately. Counter maps
remain readable and are not reset. Retained probes are additional code owners,
so use a separate run without observers to check task-only ownership.

`status` with `lifetimes:true` reports actual kernel program IDs, whether each
candidate is still resident in the service, and `lookup_errno` from a temporary
`bpf_prog_get_fd_by_id` query. The query FD closes immediately. These IDs are
diagnostics, never publication authority. Optional `lifetime_wait_ms` (0–5000)
polls nonresident IDs on this cold path; a timeout returns their current state,
not a release acknowledgement. ENOENT establishes ID removal, not physical
JIT-page reclamation. The [memory retirement case](../../../experiments/rt-live/memory-release-20261019-01-analysis.md)
retains immediate/deferred readbacks, a probe-free pair, stale-handle refusals
and fresh reloads through `tools/rt.py run`.

A running child retains its inherited immutable task view. A parent selection
changes the parent and future descendants; it does not remotely replace the
running child's view. The [in-flight service case](../../../experiments/rt-live/groups-inflight-20261019-01-analysis.md)
checks that distinction with actual version observations, parent refusal/
rollback, live request-loop brackets and complete descendant drain. It does
not establish remote process-group switching or kernel-stack quiescence for an
arbitrary interior function.


For a task-scoped synchronous workload, request restoration of the preceding
journaled selection if the workload fails:

```json
{"op":"exec","argv":["/client"],"stdout":"/output/client.stdout","rollback_on_failure":true,"expect_errno":-10}
```

The service drains the owned child tree before attempting one normal rollback.
The outer reply retains the workload error and wait status; `failure_rollback`
contains the actual ordinary rollback reply, including bindings, history and
recovery state. A successful workload keeps its selection. The option is for
synchronous task exec; global exec refuses -EOPNOTSUPP and spawn rejects it.
`expect_errno` is the host reader's declared expectation, not an instruction to
hide a failure. An unsuccessful restoration cannot be reported as a successful
trial. Completed workload data effects remain committed; this option restores
code bindings and does not implement state/effect undo or an in-guest native
oracle. Cross-guest differentials continue through the same `run` command.

The [shared mutable-file trial](../../../experiments/rt-live/file-trial-20261019-01-analysis.md)
uses three original syscall entries and two same-source resident copies, with
one inherited memfd/alias graph and separately run native Linux. It checks both
failed-trial version attribution and subsequent restored-version execution.


A synchronous named exec can use actual output from the separate native boot:

```json
{"op":"exec","argv":["/client"],"stdout":"/output/client.stdout","native_stdout":"client.stdout","rollback_on_failure":true}
```

Use this request in the ordinary `tools/rt.py run --plan PLAN --work WORK --out
RESULTS` session. `native_stdout` names an exported native-arm file relative to
its output directory. The common runner executes native first, then stages its
exact bytes as `expected_stdout` in the compiled guest. Plans with this dependency
serialize the boots; other plans keep guest concurrency. Comparison occurs after
the owned process tree drains. An output-only mismatch returns -EBADMSG(-74),
with the original `workload_errno:0` and `wait_status:0`; task-scoped
`rollback_on_failure` uses the ordinary journal restoration. A matching result
keeps the selected view. Spawn rejects an oracle; global exec supports comparison
but continues to refuse automatic task rollback. This compares captured native
output, not native execution inside the compiled guest.

The reply exports checked/equal and both byte counts. The host reader also checks
the exported bytes. This requires deterministic outputs at the chosen workload
boundary; nondeterministic output needs an existing workload-level normalization
before it is selected as an exact oracle. The [file-oracle KVM case](../../../experiments/rt-live/file-oracle-20261019-01-analysis.md)
includes a deliberately wrong-reference negative control with successful process
exit, actual restoration and subsequent shared-file work. Completed effects are
retained. The control establishes the failure path, not an observed faulty
compiled algorithm or a performance benefit.


A failed automatic rollback can itself leave a pending selection. Its
`failure_rollback` receipt remains an error and reports selection as unknown;
new exec requests then return -EOWNERDEAD without creating a child. Retry an
ordinary `rollback` with a healthy manager to recover the interrupted selection
attempt. That recovery retains history; issue another ordinary `rollback` to
undo the preceding committed view. Check the actual bindings and
`recovered_pending`, rather than treating both operations as one history pop.

For deliberate task-scoped restoration diagnostics, an exec with
`rollback_on_failure:true` may carry the existing
`selection_transport:"frozen"` or `"write-only"` control. It applies to the
nested rollback only. These use real kernel map permissions: frozen refuses
before dispatch; write-only loses the reply after program execution. The shared
host reader accepts an expected nested failure only when explicitly declared
with `expect_failure_rollback_errno:-1` and `expect_recovery_pending:true` on
that exec; default readback still requires successful restoration. Later
recovery, execution barriers, binding identities and history are checked
normally. The [file-recovery KVM evidence](../../../experiments/rt-live/file-recovery-20261019-01-analysis.md)
includes both faults, a peer that retains its view, and subsequent real file
transactions. This restores code selection and preserves completed data effects.


The named per-process interface also drives the [shared-page residency policy
case](../rt-live/residency-policy/README.md). It supplies manifests for two
verified versions of one existing entry, selects resident candidates at cold
switch points, runs concurrent real memory accesses and unwinds ordinary task
journals. No per-function runner or dispatch mechanism is added. Native output
is a declared policy oracle: Linux flags0/1 select eager/deferred behavior,
while the eager replacement intentionally overrides the deferred hint.
The measured mixed policy fails to beat retained uniform controls, so this
case receives no usefulness or independent-algorithm acceptance credit.

Whole-workload uniform comparisons share `runtime/process/policy_comparison.py`.
It requires both clients, equal job counts, positive overlap and every
requested chronological alternative, preserving native matched windows and
all request tails. The earlier group fixture retains its historical column
labels through a thin wrapper. These are workload observations; they do not
measure an isolated binding or prove a causal compiler speedup.


The [nested pipe-source case](../../../experiments/rt-live/pipe-conversion-20261019-01-analysis.md)
uses `source --component-closure` to compose selected providers dependency-first
before full graph compilation/verification. Each source edge keeps the existing
logical and physical ABI checks; failed dependencies and cycles retain refusals.
The source declaration collector also retains real callback-address prototypes,
without relaxing unsupported annotation handling. This path adds no per-call
runtime operation. The eight-name scoped example and callback workload are in
`experiments/rt-live/pipe-conversion/`; it does not implement per-process routing
for an interior callback. After retirement,restore `outputs.zip` from the
repository root before re-extracting the committed evidence with:

```sh
python3 experiments/rt-live/pipe-conversion/analyze.py \
  --raw results/rt-pipe-conversion-20261019-01 \
  --out archive/experiments/rt-live/pipe-conversion-20261019-01-data
```


Persistent cooperative workers can consume verified history views through the
same task-scoped `exec`/`spawn` command:

```json
{"op":"exec","argv":["/service"],"inherit_views":[1,2,0]}
```

The array selects positions in the current rollback history,followed by the
current view at position `history_depth`. The exported order becomes the
worker's local index order. The reply's `inherited_views` records actual checked
bindings. Invalid types/positions refuse before fork; global workloads cannot
invent task-view exports. The worker receives `RT_WORKLOAD_VIEW_FDS`; the parent
retains its flags,journal and selection. These are immutable snapshot capabilities,
not remote updates of an existing worker.

Use [cooperative_views.h](../../runtime/link/include/cooperative_views.h) with the
same SDK/libbpf as the manager. Initialize `struct rt_cooperative_views` to zero;
open with the task-manager ELF path,then call `rt_cooperative_begin(index)` and
`rt_cooperative_finish(keep)` at an idle batch boundary. Keep0 rolls back,keep1
commits. `rt_cooperative_close` restores native before releasing the consumed
handoff. Reopening requires a new handoff. A worker owns its manager/journal;
signal-handler/concurrent selection,cancellation and fork-owner reuse are not
supported. The default request layout matches the builder's32 exports; an ELF
map-size mismatch refuses before dispatch. Ordinary component calls gain no
new operation. Application cooperation is required; this is not forced remote
replacement of a running kernel frame.

The [persistent-service evidence](../../../experiments/rt-live/cooperative-20261019-01-analysis.md)
uses two existing algorithms with actual IPC and shared credentials. Its plan
is data for `tools/rt.py run`; its reader uses `report-task`. This extends
lifetime/switching evidence; previous negative usefulness results remain.

A running cooperative worker can also receive views linked after its launch,
through the same named interface:

```json
{"op":"spawn","argv":["/service"],"inherit_views":[0],"view_channel":true,"ready":true}
{"op":"link","functions":["function_name"],"catalog":"/prepared.json","require_all":true}
{"op":"offer_view","history":1}
{"op":"rollback"}
{"op":"join"}
```

Here history0 at launch is native. At its idle boundary the worker calls
`rt_cooperative_receive(&views,&index)`, then uses the existing begin/finish
operations with that index. Receiving leaves selection unchanged. The reply
reports `delivered`, `acknowledged`, `view_index` and `offered_view` bindings;
this acknowledges capability ownership, not execution or compatibility.
An active trial refuses reception with EBUSY; a forked owner refuses EXDEV.

The private channel uses two pipes and a producer pidfd pinned before fork.
Linux `pidfd_getfd` checks ptrace permission and installs a CLOEXEC reference;
the producer retains its offered descriptor until acknowledgement. Changed
credentials or missing syscall support can refuse the handoff. A lost or
invalid acknowledgement closes the channel; delivered worker leases survive
until worker close. Existing code selection is unchanged by that transport
failure. The producer may unwind its history after delivery; worker leases
remain valid. The creator serializes receive/switch/close at an idle boundary;
this API does not interrupt remote frames. Ordinary component calls gain no
operation. The [post-launch KVM case](../../../experiments/rt-live/delivery-20261019-01-analysis.md)
uses `tools/rt.py run` and its shared task reader; no experiment runner is added.

The [evolving-credential workload](../../../experiments/rt-live/credentials-20261019-01-analysis.md)
uses the same post-launch interface while native setgroups replaces credentials.
Retained children keep the old aliased graph; both compiled reader algorithms
must observe current credentials after code rollback. A real KVM stale-snapshot
control is rejected by the shared named receipts. Its plan is data only; its
reader checks current and retained vectors separately. Native COW publication
is not a pair of compiled mutable writers or a new usefulness result.

The common entry-count observer can also report fork-tree calls for one
cooperative exec lifetime. Pass checked views with ordinary `inherit_views`;
a forked worker initializes a fresh cooperative owner, and its job children
inherit its selected view. Copied live owners still refuse reuse. Optional
`process-parents.csv` / `task-parents.csv` observations let `report-task` follow
kernel-observed parent edges back to that exec root. The default observer
records up to three edges per call and permanently marks conflicting edges
unknown. Missing/cyclic edges and multiple exec lifetimes within one session earn no descendant
credit. This is removable measurement, with no unobserved call-path addition;
it is not durable PID identity or general thread attribution.

The [COW/hash example](../../../experiments/rt-live/cow-policy-20261019-01-analysis.md) uses one
named session, two worker process groups and real forked snapshot jobs. Its
native/page/hash checks pass and its full job/version observations now use
the shared reader. The fixed mixed-policy usefulness criterion fails; neither
helper-mediated native policy work nor a fast subset is promoted to full
component acceptance.

Root ownership, offered versions and parent joins are scoped by `(session, PID)`.
A root observed by another session cannot authorize these calls. Identical PID
numbers in independent sessions stay separate; repeated root PIDs within one
session still refuse as ambiguous. This does not add durable PID identity.
The [two-session KVM control](../../../experiments/rt-live/session-ownership-20261019-01-analysis.md)
uses the same data-only COW plan generator with `--sessions 2 --jobs 1 1`, then
`python3 tools/rt.py run --plan PLAN --work BUILD/run --out RESULTS/run` and
`python3 tools/rt.py report-task --run RESULTS/run --out TABLES/live`.
Its four worker groups use private rendezvous directories and separate output
paths. The small control supplies correctness evidence, not a new policy price.

`python3 tools/rt.py image --abi-catalog ORIGINAL_C_DECLARATIONS ...` also
composes the existing scalar-packet exporter after recovering a C interface
with more than five physical parameters. Accepted interfaces use four direct
arguments and a checked scalar tail; ordinary five-argument interfaces stay
direct. The existing exporter retains its pointer, annotation, tail and
argument-contract refusals. Each ABI projection consumes the previous checked
registry rather than merging conflicting projections at once. Original Linux
bodies stay intact. This adds no verifier rule or ordinary-call runtime work.
The [SQLite named-interface example](../../../experiments/rt-live/sqlite-named-20261019-01-analysis.md)
uses the same source, image, named link/switch, cooperative selection and native
differential commands. Its client receives immutable views; it loads no private
component catalogue or per-experiment runtime.

# Packaged SQLite process groups through the shared entry

The existing SQLite plan's `--sqlite-cli PATH` runs the unchanged packaged CLI
in two co-running process groups using public cooperative selection and the
same `tools/rt.py run --plan PLAN/plan.json --work BUILD --out RUN` interface.
Fork/exec children inherit each selected view; owners wait before switching and
the common producer journals roll back after descendant drain. See the
[six-boot results](../../../experiments/rt-live/sqlite-cli-20261019-01-analysis.md): mixed mappings
beat the declared uniform catalogue by7.05%/7.35% median with all losing tails
retained. Existing real entries1/new names0; per-call cost and independent
compiled mutable-algorithm PoC6 remain unaccepted.

`rt_cooperative_retire(&views, index)` drops an offered capability on the cold
path while independently pinned current/trial/previous selections remain valid.
Retired indices return EBADF; duplicate offered slots share their fd until the
last retires it. Task leases inherited by fork/exec children remain their own.
The existing SQLite plan's `--sqlite-cli PATH --retire-views` checks this through
the same shared runner: owners retire both offers, roll back and close while
their packaged children continue querying under different versions, then drain.
[Evidence and limits](../../../experiments/rt-live/cli-retirement-20261019-01-analysis.md).

The public [cooperative_effects.h](../../runtime/link/include/cooperative_effects.h)
adds a cold journal for trial-owned fd duplicates and fresh mappings. Supply a
zero-initialized `rt_cooperative_effect_trial` plus an array of
`rt_cooperative_resource` records to `rt_cooperative_effect_begin`; then create
resources through `rt_cooperative_effect_dup` / `rt_cooperative_effect_map`.
`rt_cooperative_effect_finish(keep=0)` reverses them before restoring the old
view; keep1 transfers them to the caller. The caller serializes this at an idle
boundary and must not independently close,unmap,replace or transfer journaled
resources. MAP_FIXED refuses because this journal cannot restore overwritten
mappings. Capacity refusal happens before creation. No per-call work is added.

If an inverse fails,retry abort with the remaining journal. If code restoration
fails after cleanup,`rt_cooperative_effect_recover` uses a fresh compatible
manager;completed inverses are not repeated and both code leases remain pinned
until acknowledgement. Use the same `tools/rt.py run --plan PLAN --work WORK
--out RUN --guest-jobs 2` command. The SQLite `mutable_plan.py` command-data
generator accepts `--crash-writer --effect-trials`;its resource/rollback KVM
[evidence and limitations](../../../experiments/rt-live/effect-cli-20261019-01-analysis.md) retain
an explicitly separate native baseline. This native bootstrap helper does not
journal ordinary calls,undo shared object writes or constitute a newly verified
eBPF runtime body.

The same resource-journal interface also handles an inverse that fails before
code restoration. [Actual KVM inverse refusals](../../../experiments/rt-live/inverse-cli-20261019-01-analysis.md)
retain the remaining mapping/fd and both graph leases after a middle unmap
returns ENOMEM under guest VMA pressure. Retry
`rt_cooperative_effect_finish(&trial,0)` after repairing the resource limit.
`rt_cooperative_effect_recover` returns EBUSY while inverse records remain;
transport replacement cannot finish resource cleanup. The SQLite command-data
generator/extractor accepts `--inverse-failures` alongside the existing flags.
The shared `tools/rt.py run` command remains unchanged. These are native cold
bootstrap resource checks,not shared-write undo or a new admitted runtime body.

Unemitted catalogue refusals keep their live `not_verified_current_image`
reason and errno. Both global/task services also return optional
`preparation_reason` and `preparation_stage` strings from the offered row.
These explain why preparation stopped;they cannot certify a load or change
eligibility. Structured register/ABI reports survive scratch retirement,and
specific root refusal reasons replace generic `emit: 1` preparation errors.
[Complete class refresh and live refusal evidence](../../../experiments/rt-live/register-refresh-20261019-01-analysis.md)
uses the same named batch command while a BusyBox entry stays active.

`rt_cooperative_open` prepares an owner transactionally. On a refused handoff
or manager preparation,it frees temporary state and preserves borrowed handoff
descriptors/flags for retry;success consumes the handoff as before. This is cold
owner setup and adds no ordinary component-call operation. The SQLite plan's
`--open-retry` option exercises setup refusals before both CLI process groups
run through the same `tools/rt.py run` interface.
[Actual C/KVM evidence](../../../experiments/rt-live/owner-open-20261019-01-analysis.md).

Whole per-process version catalogues use `runtime.link.catalogs.component_names` to
select every named export,including refused members,with `require_all:true`.
The SQLite read-only/writable plan generators share this helper and require
matching,nonempty,unambiguous membership across offered versions. They do not
hardcode one syscall or silently omit additional catalogue rows. Observer slots
are assigned per export;the common report attributes each executed function.
The same `tools/rt.py run` command performs actual current-image checks,
selection,workload and rollback. [Two-export KVM evidence](../../../experiments/rt-live/memory-component-20261019-01-analysis.md)
keeps a stale-image-ID refusal and its unchanged empty selection alongside the
successful whole-catalogue run. Source-derived objects must be rebuilt for a
changed image when their compiled call IDs/extern classification require it;
the live loader's refusal remains authoritative.

The current `scope:"task"` substrate routes actual syscall-table exports. It
does not supply per-task routing for arbitrary internal Linux functions. In
the [writable memory-component run](../../../experiments/rt-live/memory-helper-20261019-01-analysis.md),
vm_munmap has an ELF body and a found BTF FUNC,but task-view cold preparation
returns ENOENT because it is not a syscall-table entry. The three-name
require_all request refuses without partially publishing either valid syscall
export. Global function linking has a different entry mechanism;this task
refusal must not be counted as absent-body or linked-caller coverage. The
accepted two-export component keeps require_all and uses this same interface.

In task scope,the service now distinguishes an absent native BTF FUNC
(`missing_native_entry`,stage `native_entry`) from a later cold task-routing
ENOENT (`task_entry_unavailable`,stage `cold_link`). The latter preserves the
actual kernel errno and can mean a found internal function is outside the
current syscall-table routing substrate. Neither label grants execution or
linked-caller coverage. [KVM distinction and unchanged rollback workload](../../../experiments/rt-live/task-route-reason-20261019-01-analysis.md).

The complete two-export memory-policy demonstration now prices both `mmap` and
`munmap` in each selected view:[result and replay](../../../experiments/rt-live/memory-source-20261019-01-analysis.md).
The shared command stream also tries a refused expanded catalogue while that
component is active. `require_all:true` leaves the previous bindings and history
intact;the same workload runs afterwards and ordinary rollback restores native.
An equivalent catalogue-wide request uses the existing general command:

```json
{"op":"link_all","catalog":"expanded.json.gz","require_all":true}
```

For original-C intake,use the retained running image's source headers with its
generated build configuration via `--source-tree`;a saved `.cmd` tree can have
an older `task_struct` even when sizeof is unchanged. The existing complete
layout check catches this case. Matching source headers clear the diagnostic
without waiving initializer,field or pointer obligations;source compilation
still does not imply boundary availability,admission or task-entry eligibility.

The [expanded memory-policy case](../../../experiments/rt-live/memory-imports-20261019-01-analysis.md)
uses the same `source --component-closure` interface to grow an already-admitted
caller when a selected provider newly admits. The dependency-first source join
is recompiled and completely verified. If growth fails,the previous admitted
graph remains available and the attempted graph stays in diagnostic receipts.
Per-unit native declarations exclude every joined body and its packet mapping,
so native reconciliation cannot silently replace a joined body again. The
matching compiler recipe must support component exclusions;older recipes refuse.
No per-function adapter or extra per-call selector is introduced.

`rt.py image --import-objects COMPILED.json.gz --native-catalog CATALOG.def
--import-image VMLINUX` discovers both catalogued imports and actual image code
symbols in the scoped objects. It reports uncatalogued functions as
`missing_checked_declaration`;it never manufactures contracts or selects data.
The existing source ABI exporter then uses reviewed declarations,including
acquire/release and nullability flags. Successful admission still does not
establish a native entry ABI:the mmap helper runs inside the linked callers
while its own entry refuses `native_register_limit`.

Source manifests may label each implementation with `version`;untagged rows
provide shared exports/bodies. Preparation preserves the existing source `id`
and version on success and refusal. The shared pipeline exports one complete
catalogue per version plus an index:

```sh
python3 tools/rt.py source --manifest versions.json.gz --component-closure \
  --export-functions-file exports.txt --through prepare [source/image/tool options]
```

`exports.txt` is the ordinary newline-separated public function list. Other
selected functions still compile/verify as providers and retain their own-entry
refusals in prepared.json.gz. The generated `versions.json.gz` names the
catalogues with paths relative to its directory. Both task/global sessions and
individual named command streams can select a catalogue through the index:

```json
{"op":"link_all","catalog":{"index":"source/versions.json.gz","version":"eager"},"require_all":true}
```

A session's initial `catalog` accepts that same object. Command index paths
resolve relative to the command file;session index paths resolve relative to
the plan. Cold staging passes ordinary catalogue paths to the existing service.
For source's direct named-batch handoff,use `--runtime-version eager`. The two
SQLite plan producers also accept `--catalog-index SOURCE/versions.json.gz`,
preserving their original/eager policy roles without copying function catalogues.

The current version's provider takes precedence over an explicitly shared
provider,including when the local provider refuses. Missing/ambiguous providers
stay diagnostic refusals. Prepared same-name families require actual instance
IDs;unique-name historical receipts remain readable. The
[version handoff KVM case](../../../experiments/rt-live/memory-versions-20261019-01-analysis.md)
checks both catalogue ambiguity and an unverified version while useful views
remain selected,then runs the real workload and rolls back. These are cold
selection changes;existing per-call dispatch costs remain unmeasured.

Task-scoped acceptance and exact candidate retirement use the same named
command stream as linking:

```json
{"op":"commit"}
{"op":"retire","functions":["__x64_sys_mmap","__x64_sys_munmap"],"candidates":{"__x64_sys_mmap":0,"__x64_sys_munmap":1}}
```

`commit` accepts the current controller selection by closing its saved rollback
views. It changes no binding and drops no resident candidate, worker capability
or task lease. Subsequent rollback stops at that accepted generation; with no
new transition it returns ENOENT. Session shutdown still restores native.
Commit is idempotent and refuses EOWNERDEAD during uncertain restoration.
Global scope returns EOPNOTSUPP: this does not establish global-frame quiescence.

`retire` without `candidates` retains its all-generations behavior. With that
map, every requested function must have exactly one integer resident handle;
only those handles are considered. Current/history references still refuse
atomically, even in a mixed request containing an otherwise unused candidate.
Wrong-function handles refuse; malformed maps cannot broaden to all versions.
Retirement does not reuse handles or change their version numbers. This allows
an accepted generation to remain selected while obsolete producer handles are
retired and older workers finish through independent leases. Commit knowingly
discards those controller undo points; it neither undoes shared-state effects
nor asserts that any worker has drained. [KVM evidence and limits](../../../experiments/rt-live/memory-generation-20261019-01-analysis.md).

Already owned view capabilities can be delegated between cooperating tasks over
private offer/acknowledgement pipes and a producer pidfd opened before fork:

```c
struct rt_cooperative_transfer transfer = {0};
rt_cooperative_delegate_begin(&producer, offered_index, offer_pipe, &transfer);
/* The receiving task uses its own initialized owner at an idle boundary. */
rt_cooperative_import(&worker, offer_pipe, ack_pipe, producer_pidfd, &worker_index);
rt_cooperative_delegate_finish(&transfer, ack_pipe, expected_worker_index);
```

Begin independently duplicates the offered descriptor before sending its number.
The receiver uses the existing pidfd_getfd permission check and gets a CLOEXEC
lease. Receipt appends a worker slot and changes no selection; ordinary begin
performs the L1 view/context checks. Native views carry no descriptor. Import
asserts neither compatibility nor execution. Successful acknowledgement releases
the outgoing lease; missing, malformed or wrong-index acknowledgement retains
it. After failure, stop using that channel. Only after draining the receiving
task may the caller explicitly `rt_cooperative_delegate_release(&transfer)`.
There is no inferred remote quiescence. Caller-owned channels require one
serialized producer and consumer; copied owners and pending trials refuse before
sending/receiving. These cold operations introduce no component-call instruction,
lookup or lock. The ordinary named `offer_view` remains the controller entry.
[KVM application evidence](../../../experiments/rt-live/live-delegation-20261019-01-analysis.md).

Named `offer_view` pins the source descriptor before publishing its number to
an already running workload. A successful matching acknowledgement releases
that private CLOEXEC lease. On send/acknowledgement failure or the real10-second
acknowledgement timeout, the channel closes and the source lease remains until
`join` drains the complete owned process tree, including adopted descendants.
Controller `unlink`, `commit` and candidate `retire` can proceed meanwhile:
a queued late receiver still imports the original capability, even if the
controller's ordinary fd number was closed and reused. Late acknowledgement
failure does not select a view or undo an already imported receiving lease.
`offer_view`/`job_status` report `retained_offer_leases`; completed workload
receipts also report `released_offer_leases`. An incomplete drain retains its
pins and refuses a subsequent start. Historical receipts without these fields
remain readable;new receipts are checked for premature release and drain leaks.

The same `tools/rt.py run --plan PLAN --work WORK --out OUT --guest-jobs 1`
entry point runs the bounded regression. Generate its data with
`python3 experiments/rt-live/sqlite-named/plan.py --late-offer --blocks 1`
and the existing required image/controller/manager/application/catalogue/CLI
arguments. The fixture waits for ordinary flushed named replies, consumes the
queued offer after producer retirement/reload, trials the original policy,
then delegates original/eager views to both persistent SQLite groups.
There is no timeout override or new call-path operation.
[Old/fixed KVM comparison](../../../experiments/rt-live/late-offer-20261019-01-analysis.md).

Outgoing `rt_cooperative_transfer` records are private cold owners: keep the
zero-initialized record at its begin address until acknowledgement or post-drain
release. Copies, including same-thread and stale copies after fd reuse, return
EXDEV before descriptor release or acknowledgement reads. Rebuild clients and
initialize fresh records after the private x86-64 record changes from8 to16 bytes;
this is not migration of a live record or kernel data. Wire records and ordinary
component calls are unchanged. [Actual queued-lease repair and KVM evidence](../../../experiments/rt-live/transfer-alias-20261019-01-analysis.md).

The existing SQLite command-data generator can exercise that boundary:

```sh
python3 experiments/rt-live/sqlite-named/plan.py --transfer-alias --live-offers --blocks 1 [existing required inputs]
python3 tools/rt.py run --plan PLAN/plan.json --work WORK --out RUN --guest-jobs 1
```

It checks four real transfers to the two process groups, then runs the ordinary
CLI workload through the same named service. The old-code reproduction remains
a failed workload; successful cleanup does not turn it into a pass.

Task-view journals also keep their initialized address until close. Same-thread
copies return EXDEV before begin/commit/rollback/init/close can dispatch or release
another owner's lease. Rebuild clients and initialize fresh private owners after
the x86-64 record grows20→32 bytes;kernel state and wire layouts stay unchanged.
`rt_cooperative_open` performs its one private preparation-to-publication move
internally. [Real active-journal failure and KVM repair](../../../experiments/rt-live/owner-alias-20261019-01-analysis.md).
The SQLite plan's `--owner-alias --live-offers --blocks 1` checks four actual
journals through the same `tools/rt.py run --plan PLAN/plan.json` entry, then runs
the ordinary two-group CLI workload. This is a cold ownership check,with no
ordinary component-call operation or new per-call timing claim.

A fresh original-source receipt can replace an earlier stale-image refusal in
a caller's next catalog. Keep one explicitly selected row per function in a
global snapshot;two rows with the same name are a real ambiguous_candidate
refusal,even if one is an old preparation failure. Separate component-version
catalogs remain explicit. The [credential/PELT arrival replay](../../../experiments/rt-live/scheduler-arrivals-20261019-01-analysis.md)
uses the same `source`, `intake`, `compile` and `batch --interface named` entries.
Complete source admission does not discharge an implicit BPF-runner RCU scope
for an ordinary native caller;current cold execution_context refusals stay
native. Aggregate workload equality cannot supply missing function-entry hits.
