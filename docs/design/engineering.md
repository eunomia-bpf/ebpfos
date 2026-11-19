# Engineering: one layout, one pipeline, one toolchain

Operator, 2026-11-05: "你去设计一下完整的目录结构和开发框架, 包括编译框架和编译工具链? 确保只有一条, 工程化也做好. 这个最高优先级"

## Highest priority: one kernel, one worktree, one image, one base

Operator, 2026-11-11: "一个 workspace 里面只能一个 ... 内核版本只有一个吧? 也只有一个 worktree? 删掉所有别的内核版本. 任何时候只允许一个镜像和一个底座. 所有原始数据不允许删掉, 不允许建立任何新的 worktree. 明确记录." and "这个规则要记录在好几个地方, 最高优先级".

- Each Workspace holds exactly one kernel version, the repository's `kernel` submodule, and exactly one worktree, the shared checkout at `/workspaces/repository`.
- At any time there is one image and one base: the persistent tree's compiled image and the Native kernel it is built from. Comparisons run against that one base. No second stock build, stock image, job snapshot holding kernel source, kernel worktree or other kernel version exists beside them.
- Never create a worktree, clone, snapshot or other source copy, for any reason.
- Raw data is never deleted. When disk runs short, move raw data or ask for space.
- This rule overrides any older rule, brief or document that says otherwise.

## Everything runs in parallel

Operator, 2026-11-11: "所有都必须是多线程并行, 不要单线程的算法, 记住". Every tool, pass and pipeline stage uses all cores (thread pools over independent units, parallel make, parallel guests). A step that runs on one core for more than a minute is a defect to fix.


This document is the target for how the project is built, tested and measured. It governs layout and process only. It adds no check to the kernel, compiler or runtime ([changes.md](changes.md), 2026-11-04).

## Why

Measured on 2026-11-04:

- 36 of 39 runnable processes were compiling, and no guest was running.
- 32 `/workspaces/*-inputs` folders, 20 private `build` folders and 33 compiler folders: each lane builds its own kernel, tools and inputs.
- One complete Source stage takes 2 to 5 hours, and it was repeated per lane and per commit.
- Several entry points do the same job: 85 `tools.eval` commands, 11 `tools/compiler.py` areas with their own commands, `tools/aot/rung.py`, `build.py`, `prepare.py` and `census.py`, `whole_kernel/build*.sh`, `scripts/*.sh`, `tests/toolchain.py`.
- Tools are built in several places (`tools/aot/build.py::compile_pass`, shell recipes, test setup). Guests start in several places (`tools/kvm_guest`, `whole_image/run.py`, `native_set/run_kvm.py`, `capture-features.sh`).
- Behaviour is passed through 251 distinct `EBPFOS_*` variables and 392 `os.environ` uses.
- Of 143 review rows, 89 are duplicate implementations. Lanes do not find what exists.
- About a fifth of a week's commits were restarts, cleanup, re-preparation or re-qualification, and roughly half of the tokens on local lanes went to turns that mostly waited.

Environment cleanup, 2026-11-19 (KOPS; coordinator's 09:38 baseline: 227 distinct
`EBPFOS_*` variables and 422 `os.environ` uses). These are a newer inventory,
not a replacement for the November 4 observation above. Progress is recorded
per migrated caller/consumer group; archived historical sources remain intact.
Each row is scoped to its named callers and selectors; a name may remain at
another boundary. These scoped removals are not a claim that the whole
repository's environment cleanup has finished.

| Caller/consumer group | Distinct environment variables before → after | `os.environ` occurrences before → after | Replacement |
| --- | ---: | ---: | --- |
| `tools/eval/ptview.py`, `ptview_pcid.py`, `runtime/tests/test_ptview_kvm.py` | 5 → 0 | 8 → 0 | Explicit inputs, whole-read mode, PTI, CPU and image arguments; shared pytest `--guest-config` file |
| Runtime tree selection in image-tier, kernel-rule, native-call, scalar-context and image-canary tests, with `perf.mk` callers | 3 → 0 (2 `EBPFOS_*`, 1 `PERF_*`) | 8 → 0 | Shared `--runtime-tree` and `--source-baseline` pytest arguments; attribution recipes retain their make-variable choices |
| Linux-source image check and its retained-components caller | 5 → 0 | 6 → 0 | Per-file `--guest-config` arguments for inputs, module, callback, target and expected trusted-call result; shared case reader preserves directory fallback |
| Image-canary, image-link, image-tier and image-workload controls (remaining settings) | 10 → 0 | 16 → 0 | Canary arguments in `--guest-config`; shared `--image-link-inputs`, `--tier-loader` and `--aot-export` pytest arguments |
| Kernel-rule controls (remaining settings) | 7 → 0 | 12 → 0 | Per-file `--guest-config` inputs, held/tracing/worker/composite controls, data-baseline expectation and dispatch route |
| Generated-operation host input/mode selectors | 32 → 0 (`RT_*`) | 6 → 0 | Node/file/directory entries in the same guest config replace the mode-to-variable table; explicit SDK and pahole arguments |
| Dynamic-epoch controls (remaining environment settings) | 7 → 0 (`RT_*`) | 9 → 0 | Arguments in the same guest config; existing explicit preserve/grow/nested callers retain their choices |
| Live replacement, its projected-formals caller, and autobind input selection | 6 → 0 (3 `EBPFOS_*`, 3 `RT_*`) | 5 → 0 | Per-node guest-config inputs and live-run document; autobind QMP and boot arguments stay explicit |
| Dead `EBPFOS_SOURCE_CACHE` writes in projected-formals, readonly qualification and export-speed comparison | 1 → 0 | 3 → 2 | Remove three writes; tracked code has no reader, and the comparison calls the current census exporter |
| Dead static-call BTF and whole-kernel cache-policy settings | 2 → 0 | 1 → 0 | Remove settings with no current consumer; retain the actual image BTF, feature capture, table and explicit cache arguments |
| Pointer-global BTF, unused-argument BTF and callback-owner selection | 3 → 0 | 3 → 0 | Shared case-option reader; explicit `--btf`, `--codegen`, `--module` and `--optional-owner` settings; direct supplied arguments retain precedence |
| Component native/source/version/table/cgroup/epoch inputs, modes and host epoch fixture | 9 → 0 (`RT_*`) | 10 → 0 | Shared `--inputs` and `--modes` guest-config options; existing `oracle,objects` defaults retained |
| Pointer core, side fields, enum/object epochs, object fields/lifetime, layout users and static populations | 13 → 0 (`RT_*`) | 14 → 0 | Shared guest-config inputs and declared mode flags; static populations pass the same config to the existing layout-user control, replacing the environment bridge |
| Minimal-holder discovery control and its tree recipe | 1 → 0 (`RT_*`) | 1 → 0 | Explicit `--minimal-holders-inputs`; preparation prerequisites, workload and image selection are unchanged |
| Memory-move and reference-inference tools, required-call controls, profile and state-budget baselines | 14 → 0 (`WK_*`, `MEMORY_*`, `NATIVE_*`, `BPF_*`) | 9 → 0 | Shared tool/input/baseline options; required-declaration and explicit wrappers forward arguments directly to their existing control |
| Section-metadata fixture tools, shared pool preparation and its two launchers | 8 → 0 (`SECTION_*`, `WK_*`, `RT_*`) | 45 → 0 | The same guest config supplies separate compiler/driver roles and pahole; shared preparation receives explicit arguments and keeps its existing fallback |
| Obsolete test-tools header staging, startup/forwarding and its launchers | 1 → 0 (`EBPFOS_TEST_TOOLS`) | 8 → 2 | The two header consumers use the UAPI beside the selected shared libbpf; remove 19 unused imports and the dead directory selector/forwarding while preserving unrelated environment values |
| Legacy module-storage constant-result launcher handoff | 2 → 0 (overlaps earlier groups) | 1 → 0 | Repair the missed caller with the same guest config; selected values, target and image stay the same |
| KOperation binding tool/mode settings and the remaining host/guest encoder selection | 6 → 0 (`WK_*`, `KOP_*`, `RT_*`; overlaps with earlier groups) | 8 → 0 | Both make callers write guest config; preparation/count mode remain make arguments; the host encoder default moves from startup environment into its existing test-helper module |
| Shared guest export transport and the measurement boot bridge | 1 → 0 (`KVM_EXPORT_TRANSPORT`) | 3 → 0 | Existing `export_transport` config field becomes an explicit guest argument and launcher prefix; parent serial and launcher RAM defaults stay distinct |
| Trusted-load prepared inputs | 1 → 0 (`EBPFOS_TRUSTED_LOAD_INPUTS`) | 1 → 0 | Shared `--inputs` case option; full and recursion-only controls retain their input closure and launch mode |
| Native word-memory and value-encoder host controls | 2 → 0 (`WK_NATIVE_CODEGEN`, `WK_NATIVE_PAHOLE`) | 2 → 0 | Shared `--codegen` and `--pahole` case options; omitted tools still skip |
| Compiler regression input mapping | 1 → 0 (`COMPILER_TEST_CONFIG`) | 2 → 0 | The same pytest case-config file reaches lit and its existing helper adapter through explicit arguments; `%compiler_case` replaces 50 inline launches in 49 specifications |
| Standalone context, state and AOT-export fixture configuration | 6 → 0 (2 `EBPFOS_*`, `EBPFOS_CONTEXT_RESULTS_CSV`, `AOTJIT_INPUTS`, 2 `F8_*`) | 52 → 0 | Shared case options for inputs, result CSV and derived tools; twelve repeated tool-selection pairs use one helper, with existing build defaults retained |
| Receipt journal lookup in the function table and measurement refresh | 1 → 1 (`EBPFOS_FUNCTION_EVENTS` retained for compatibility) | 3 → 1 | One resolver prefers explicit command/receipt context; workload launch config and threaded guest calls carry that path directly |

The L8 and L8b extractors and the six measurement definitions are unchanged.
This migration changes neither the frozen kernel/compiler nor their compiled
products. Validation uses the existing host command control, `make -n` and
retained raw extracts; it starts no guest and builds no image.
The first step passed queued host control 961 on `6e57bd492e`; extracting the
retained L8 `kvm-10` and L8b `kvm-on-11` archives reproduced all 14 published
rows, with only the new raw-directory prefix differing.
The generated-operation host migration retains the existing guest-side
retired-return controller switch in the launch script. It does not change
the installed controller's interface or claim that all guest-internal
environment uses have been migrated.

The first batch ends at `57928924c0`. Across its 15 groups, 35 `EBPFOS_*`
selectors moved to arguments/config and three dead settings were removed;
other prefixes were migrated by the same mechanism. Those first 15 groups total
118 selectors and 109 removed `os.environ` occurrences. Final host control
970 passes three existing items; 971 collects 122 guest items from 38 affected
modules and deselects five host items, without executing a guest item. Details
and retained raw paths are in
[`environment-cleanup-20261119.json`](../../experiments/testclean/environment-cleanup-20261119.json).

For reproducible before/after observations, compare `36986f4bbd` and
`57928924c0` with identical Git pathspecs. All tracked `*.py` files contain
468 → 359 literal `os.environ` occurrences. Excluding `archive/**`,
`history/**` and `experiments/proto/**` gives 406 → 297 (the standalone
verifier remains included). Counting matching lines instead gives 431 → 324
for all tracked Python, or 369 → 262 with those exclusions. These explicit
scopes and units are recorded independently of the coordinator's 09:38
inventory, whose scan method and source snapshot were not supplied. Distinct
`EBPFOS_` tokens in tracked py/sh/mk/c/h/cpp/cc/Makefile/CMakeLists.txt sources
are 229 → 201, or 217 → 178 with those archive exclusions; these token
counts include macros and historical strings and do not count live settings.
No permanent scanner or acceptance threshold was added. Remaining work
includes test-tools header staging, transport and receipt/library selection,
and the environment ABI still consumed by the frozen compiler.
The next group removes the section-metadata fixture's 45 literal occurrences
on 42 matching lines, including two shared preparation-helper sites. Its
launchers use the shared guest-config writer, also reused by the existing L8,
Linux-source and live-replacement launchers. Compiler protocol variables
consumed by frozen tools remain at that boundary; no compiled input changes.
This group passed host control 972 (one existing item, 2.35 seconds) and
collection 973 (39 items, 1.28 seconds, none executed). The unchanged raw
extractors again reproduced all 14 historical L8/L8b rows apart from their
raw-directory prefix. At `fb3fb173ea`, all tracked Python contains 314
occurrences, or 252 outside archive/history/proto. The two completed batches
therefore remove 154 occurrences across 16 named groups; these remain scoped
source observations, not new verified-definition results.
The SDK-staging group passed host control 974 (one existing item, 2.09 seconds)
and collection 975 (22 items, 3.12 seconds, none executed). The library lookup
is mocked, so validation builds no library or compiler. At `06d794eebf`, the
same occurrence counts are 308 for all tracked Python and 246 outside the
archive/history/proto scope. Obsolete staging copies are no longer created;
archived source and raw data are preserved. Repository-wide migration and
legacy producer handoff repair continue.
That missed handoff now passes host control 976 (one existing item, 2.12
seconds). The actual migrated consumer reads the launcher's selected inputs
and encoder from its written config; the child launch is mocked. An existing
retired `prepare_tools` dependency is isolated to the build-only branch before
any build-side operation. That branch remains unavailable and unexecuted.
Binding/encoder control 977 passes one existing item in 2.21 seconds; 978
collects eight host items and deselects one guest item in 0.44 seconds, running
none. The host encoder fallback and guest `pahole` default are retained.
At `0597100139`, all tracked Python contains 299 occurrences, or 237 outside
archive/history/proto: a reduction of 169 occurrences from `36986f4bbd`.
These row-scoped selector counts overlap; they are not a census of unique
live variables. No new definition proof or whole-root test pass is claimed.
Transport control 979 on `4e7b3f58bc` passes four existing host items in
2.37 seconds. It covers the actual workload-config handoff with guest launch
mocked, transport forwarding to mocked preparation, unchanged child arguments,
parent-death cleanup and console inactivity using ordinary Python children.
No guest or compiler runs. All tracked Python now contains 296 occurrences,
or 234 outside archive/history/proto: 172 fewer than `36986f4bbd`.
The next controls also preserve the installed guest-library protocol:
`component_version._default_library` selects the shared SDK product instead
of installing a private temporary copy, while explicit packaging and
`RT_COMPONENT_LIBRARY` retain their existing interfaces. Host 980 passes one
item in 2.15 seconds; native-control host 981 passes one in 2.18 seconds,
with compiler calls mocked, and collection 982 finds eight items in 0.54 seconds.
Compiler-config control 983 passes one item in 1.13 seconds, including lit
substitution with a configuration path containing spaces; 984 collects all
61 specifications in 0.13 seconds. Its `--compiler-config` pytest spelling is
an alias for the shared `--guest-config`, not a second configuration.

At `bbc9a70090`, standalone fixture configuration removes 52 occurrences.
Setup plan 985 completes with no tests executed; collection 987 finds 19
standalone and two production trusted-load items in 0.42 seconds, executing
none. These are configuration/import observations, not new safety proofs.
Control 986 exposed one erroneous assertion against a private pytest
attribute (one failure, one pass). The correction uses public `getoption`;
control 988 on `dc42cb2bcb` passes both affected host items in 2.71 seconds.
The failed attempt and all raw output remain available.

The source scopes at `dc42cb2bcb` contain 239 occurrences in all tracked
Python, or 177 outside archive/history/proto. This continuation removes
60 occurrences: eight outside the standalone verifier and 52 inside its
fixtures. Cumulative removal from `36986f4bbd` is 229. Excluding the standalone
verifier as well, this continuation changes 183 → 175. These units remain
separate from the coordinator's distinct-variable inventory. The unchanged
extractors again reproduce the five L8 and nine L8b published rows, apart
from the retained-data directory prefix. No image, library or compiler was
built and no guest ran. Receipt propagation and historical/frozen compiler
environment interfaces remain for further migration.
Receipt-context step `ad63d290ea` passes eight existing host items in control
989 (2.91 seconds). They exercise explicit-versus-legacy journal selection,
context restoration, two parallel recording callbacks, workload handoff,
unchanged command equality for a new receipt, and existing resume/lifecycle
behavior. Guest calls are mocked or ordinary Python children; no guest runs.
The legacy writer/command bridge remains, so this is a compatibility step,
not the removal of that environment variable. Two repeated reads are merged:
all tracked Python has237 occurrences, or175 outside archive/history/proto,
at this source snapshot. Cumulative source reduction is231, with62 in this
continuation (52 standalone fixture removals, eight other removals and two
consolidated reads). The remaining bridge needs explicit tree/saved-command
propagation while retaining child observations and resume behavior.
The nested-measurement follow-up `473f9aed68` retains the owner's selected
journal when creating its own observation state. Control990 passes the
affected existing host item in1.17 seconds, with the legacy environment
empty; no guest runs and the source occurrence counts above stay unchanged.
Tree-context step `7cdb5f61f9` passes control991: three existing host items in
11.55 seconds. The shared pipeline and step script forward an optional journal
as a make argument; measurement recipes use the common evaluation command,
and `live-in-window` carries the same context. Recording make fixtures and
`make -n` preserve spaces, quotes and dollars without building anything.
The fixtures execute committed test code through a symlink, not a copied or
generated script. No environment reference is removed in this handoff step;
it prepares the remaining receipt-writer migration.
Saved-command step `a27148bc6e` passes control992: five existing host items in
1.75 seconds. The pytest hook removes all four process-environment operations
and scopes its journal explicitly. New descriptors declare the supported
argument position; older arbitrary commands receive the legacy value only
in their child environment, preserving a saved explicit override. The
requested command remains the resume input; status records the exact
`invocation` when passive recording arguments differ. Ordinary Python
observers exercise both protocols and the override, with receiver changes
reusing completed work and retaining its original status. No guest runs.

Across the same Git scopes, all tracked Python changes237→234, and the
archive/history/proto exclusion changes175→172. Four hook operations are
removed; one new host-test expression checks only whether the inherited
variable is present, using its exit status and printing no value. Net source
reduction is three occurrences, not removal of the legacy interface itself.
The frozen kernel/compiler, images, measurement definitions and census
settings are unchanged.
The final grouped receipt controls at `e47851efed` pass nine existing host
items in control993 (11.98 seconds). Saved-command cases are isolated in a
named test helper and tree assertions remain explicit; no test item was added.
The retired `PIPELINE_LOCKED_TREE` hint is also removed: the canonical runner
always cleared it, so its downstream conditional could never pass ownership
of a held lease. Its standalone tool's explicit option remains available.
Control994 on `57243342db` passes the affected host item in11.39 seconds.
CORE subsequently found that its option assertion missed Make's removal of
a leading recipe dash. Control998 below replaces that assertion and supplies
a positive dry-run control;994 alone did not establish the flag's absence.
No Python occurrence count changes in this final step: all234, or172 with
the existing archive/history/proto exclusions. The unchanged extractors
again reproduce all14historical L8/L8b rows apart from their raw prefix.

The archive/configuration continuation through `e5ffec57a2` migrates three
further boundaries: component census selects its loader archive only from
the existing recipe's `libbpf` field; the shared tool CLI selects backend
source through `--bpf-source` (default `auto`); and the runtime passes its
`source_tree` as the native packager's `--kernel-source` argument. Existing
native-backend callers already supply their backend argument. The historical
runner archive protocol and build-entry script remain compatible; neither
selector is claimed removed from every historical interface.

Control995 passes four host items in1.31seconds,996 three in1.31seconds.
Control997 retains one test-import failure and one pass; `e5ffec57a2` fixes
the namespace import and the lease-hint assertion. Control998 passes four
existing host items in11.73seconds. Clang and tool locators are intercepted;
the actual native shell dispatch writes arguments through the committed
recorder, and the old lease conditional is a positive `make -n` control.
No compiler/library/unit/image build or guest runs. Compiler implementation,
kernel pin, stored products, benchmark settings and measurement definitions
stay frozen.

At this source snapshot, literal Python `os.environ` occurrences change
234→232 across all tracked Python, or172→170 with the same archive/history/
proto exclusions. Three production references are removed and one explicit
test environment setup is added. The cumulative reductions from468/406 are
236 in either scope. These are source occurrences, not distinct selectors
or new verified definitions. Historical extractors are unchanged after the
previous14-row reproduction; this continuation does not rerun their work.

The encoder continuation at `f3818192a7` moves the tree's Native/AOT calls
and retained-prefix link caller to `--pahole-binary PATH`. The shared build
command supplies that selection only to its child environment, and uses the
same selection when tracking encoder dependencies. The existing shell wrapper
and inherited legacy selection remain supported. Module-storage preparation
now scopes its encoder to its two Kbuild children instead of changing the
process environment; retained-input checks leave that environment unchanged.

Control999 retains one fixture failure and two passes in11.83seconds: its
interceptor stopped at `olddefconfig`, before the native command whose
environment it intended to inspect. `f3818192a7` records that preliminary
call without execution and stops at the native call. Control1000 passes
three existing host items in11.72seconds. It checks actual CLI handoff,
explicit and inherited encoder/dependency inputs, intercepted retained-link
and module-check entries, and a native recipe dry-run. No Make build, encoder,
compiler or guest executes; the same compiled products and settings remain.

Python source occurrences change232→230all tracked,170→168outside archive/
history/proto. Two producer references disappear, one repeated query is
consolidated onto the already-created child environment, and one host assertion
is added. `PAHOLE_BINARY` is still the wrapper protocol, not an eliminated
variable. Cumulative source reduction from468/406 is238 in both scopes.

The standalone effects-cache boundary is migrated at `6f412fce2e`:
`--cache-root`/`cache_root` reaches contract comparison, scalar certification,
history/replay and standalone runtime batches, including the control program's
child commands. The default remains `/var/tmp/ebpfos-effects-cache`; supplying
an existing checker still bypasses construction. The duplicated namespace in
the standalone plan import is also corrected. All C++ comparison/checking
implementations remain untouched and disconnected from product compilation.

The existing standalone effects control program gains a configuration-only
mode and a verifier-local Make target, with no new public test node or product
target dependency. Job1001 completes10configuration control groups. Compiler,
installation, comparison, source-reader and Lean work are intercepted; emitted
`allowed` fixture values are mock data, not effect proofs. The result records
zero compiler/comparison/Lean/KVM runs. No image, unit, kernel or library build
occurs. Both standalone and generic tree-wrapper dry runs select only this
host configuration mode.

The sole standalone `EBPFOS_EFFECTS_CACHE` reader is removed. Literal Python
source counts230→229all tracked,168→167outside archive/history/proto (the
standalone directory is included in both). Cumulative reduction from468/406
is239 in either scope. Frozen compiler ABI, installed guest and legacy
callback protocols remain separate from this completed cache selection.

The per-CPU BTF comparison now supplies its captured-tool search path to
the shared reader (`1017b41e95`), removing both process-wide `PATH` writes.
The ordinary default lookup, inherited unset/empty path semantics, split-BTF
flags and kernel-tool fallback stay the same. The BTF-order comparison body
is unchanged apart from removing its environment-restoration scope.

Control1002 passes the existing build-script host item in11.66seconds. Two
concurrent readers exercise unset, empty and populated inherited paths with
bpftool intercepted and object parsing stopped before comparison. Parent
environment assertions run during lookup and after failure; no compiler,
BTF tool, image build, object comparison or guest executes. No test node
or verification rule is added.

The batch removes two production `os.environ` references and adds two host
assertions, giving zero net source-occurrence change. Its parent `053ea39591`
and validated source both contain232all tracked Python occurrences,170outside
archive/history/proto. The concurrent regression-matrix repair `184421964d`
added three environment-copy/PYTHONPATH references since the prior229/167
snapshot. Those are included in the current baseline differences236/236;
they are not attributed to this BTF cleanup or counted as removed selectors.

The legacy archive fallback continuation (`080a1e1def`) passes selected paths
to the existing build adapter's `library` argument. Its independent runner's
archive getter is bound only for the build context, then restored on success
or failure. Hub and scoped-controller fallbacks no longer write the process
environment. External legacy readers and the explicit-missing-input behavior
remain; the current shared CMake builder receives the same arguments as before.

Control1003 passes two existing image-input host items in1.22seconds, using
a fake legacy builder and metadata-only archive fixture. It exercises actual
fallback selection, default/explicit adapter context and restoration after
an exception. No source capture, real compiler, library/unit/image build or
guest runs. Public test membership, compiler implementation and measurement
definitions stay unchanged.

Two production environment-write occurrences disappear and two test setup
occurrences are added. The source totals remain232all tracked Python and170
outside archive/history/proto, with a zero net delta for this batch. The
archive environment ABI is retained; only its process-wide fallback writers
are replaced by explicit adapter arguments.

Shared tool-build parallelism is now an explicit `--jobs`/`jobs` input
(`edc12fcb9d`), translated to the existing CMake child environment. Omission
retains inherited/default behavior. The tool-build caller passes its original
worker count; benchmark and compiler settings are unchanged. `935846524d`
composes PYTHONPATH from the existing child-environment copy, preserving its
prefix and inherited suffix. `b08867c56f` routes single-target builds through
the existing grouped builder, keeping one CMake-build implementation.

Controls1004/1005/1006 each pass the same existing focused host item in
1.09/1.06/1.11seconds after their respective source changes. CMake, installation,
directory creation and lock operations are intercepted; CLI/API configure,
single/group builds, locator/install handoffs and the caller's first-failure
behavior are exercised. No compiled artifact or source copy is produced.
No public test node, kernel/image build, guest or new definition proof occurs.

Literal Python environment occurrences change232→231all tracked,170→169with
the existing exclusions: one repeated PYTHONPATH query is consolidated. The
standard PYTHONPATH and CMake parallel environment protocols remain supported.
Current baseline differences are237/237; no variable-removal count is inferred.

The remaining observed interface boundaries are recorded in the existing
[cleanup analysis](../../experiments/testclean/analysis.md#remaining-protocol-handoff-november-19).
They include frozen compiler readers, installed guest and legacy callback
clients, plus standard child-environment propagation. The231/169source
occurrences therefore remain literal source observations, not a live-selector
inventory. This documentation-only handoff reuses the completed controls and
changes no count, setting, build input or measurement definition.

The later diagnostic-only cleanup (`b9209fed9a`) changes23obsolete environment
instructions to the helpers' existing keyword names across19files:23 →0in
those messages, with0live environment readers removed. Skip conditions and
caller routing stay unchanged; these helpers are not newly connected to
`--guest-config`. Queue1011collects34guest items in4.58s and executes0.
This changes neither the recorded231/169literal-query snapshot nor the
frozen compiler/guest protocols; it is not a live-variable reduction count.

`36c9a550fc` moves one additional Python configuration selector,
`EBPFOS_IMAGE_CONTRACTS`, from the caller's environment dictionary to the
explicit `contracts` argument/source JSON field and image command option.
Production selector lookups change1 →0; this removes0`os.environ` occurrences
and leaves the earlier231/169snapshot unchanged. The existing recipe is
optional, its compiler passes are unchanged, and the frozen compiler ABI
stays intact. Queue1012passes the existing host item in11.61s with compiler,
codegen and scope-tool calls intercepted; builds/guests/new proofs stay0.

The following documentation-only correction removes18obsolete selector
instructions (13distinct retired names) from the current testing guide and
runtime image guide. Both now describe the existing `--guest-config` file
entries and parser options; the examples keep their test modes/workloads.
Runtime readers and the literal-query snapshot do not change. Historical
experiment commands remain intact; no job, build, guest or test item is added.

`5121d25a16` removes the historical controller's process-wide `TMPDIR` write
(1 →0) and passes its existing work path explicitly to child adapters.
The standard child setting remains. Local literal `os.environ` occurrences
change4 →1in the controller and0 →6in test support (combined4 →7); this is
scoping/query consolidation with added controls, not variable elimination.
The earlier231/169whole-source observation stays attributed to its revision.
Queue1013passes the existing item in3.11s,16workers/4GiB, with all children
and scratch sampling intercepted. Historical compiler/source/census paths
are not executed or restored; builds/guests/new proofs stay0.

## Principles

1. **One path.** Every result (a rung's A and B, the six numbers, a function check, a lane's experiment) comes from the same stages, run by the same command, with the same tools.
2. **Nothing is built twice.** A stage's output is stored under the hash of everything it depends on. Same inputs, same output, no work.
3. **Lanes own code, not builds.** No lane keeps private inputs or starts a heavy build by itself. It submits a job and ends its turn.
4. **Waiting costs nothing.** A finished job wakes the lane. No model call polls.
5. **Generated, not written.** Verdicts and numbers come from receipts.

## Three minutes from edit to boot

Operator, 2026-11-07: "编译是不是先解决问题? 是不是修改内核代码或者 toolchain 之后 3 min 必须能启动看到结果? 你想想"

Measured on rung 1 (runs 353 and 402): native 338 s; source 763 s when every unit was reused and 5,816 s after a kernel type change (the type stages were keyed on the whole kernel's BTF until bae52aad8b); corpus 5,094 s; bind 1,870 s; export (A) 2,448 s; link and boot (B) about 180 s. Every stage after source redoes all 21,000 units on every run, so any change costs about three hours, although almost nothing changed. A job that long runs on a snapshot that main has left behind by the time it reaches A and B.

**Target.** After a change to the kernel or the toolchain, rung 1 boots with the change and shows its result within three minutes. This comes before more rung runs: a loop of minutes is what lets every other fix be checked.

**How.** Build like a kernel developer: one persistent build tree per configuration, updated in place from main, where each stage touches only what changed.
- `native`: Kbuild incremental in that tree; only changed files recompile. If the LTO relink alone exceeds the budget, use LLVM's ThinLTO cache.
- `source`, `corpus`, `bind`: one Ninja edge per unit and stage in that tree. Ninja reruns the edges whose inputs changed, and `restat` stops at an unchanged output. Unchanged units are neither restored nor copied. The unit store remains the shared cache that fills a new tree; it is not the loop.
- `export` (A): only objects whose bytes or verifier inputs changed load, in one guest with parallel loads; every other verdict stays.
- `link` and `boot` (B): relink with the changed objects and boot.
- A toolchain change reruns its stage for each unit it applies to as batched work per process, not one process per unit and stage; later stages run only for units whose output changed.

Every job, acceptance and measurement included, builds the one shared checkout in the persistent tree (highest-priority rule above; per-job snapshots were removed on 2026-11-11).

## Operator requirements for the build

Each line is the operator's requirement in their words, with the date; the
coordinator applies it to every stage, and AGENTS.md carries the rules lanes
follow.

1. Three minutes from a kernel or toolchain edit to a booted result (2026-11-07: "是不是修改内核代码或者 toolchain 之后 3 min 必须能启动看到结果?").
2. Fast builds on will first, easy development (2026-11-07: "先确保 will 上快速构建, 开发容易开发").
3. One build system, make, with make's own dependency rules (2026-11-07: "都用 make, 统一 make", "是用 make 自己的写以来方式吧").
4. Nothing is ever built from scratch (2026-11-07: "严禁任何场景从头构建").
5. No script deletes anything to rebuild it, and the toolchain contains no rm (2026-11-07: "任何脚本也都不应该删掉东西重新构建", "工具链里面也没任何 rm, 确保").
6. Our own content-hash caches are deleted, and no sha256 or other hash of our own appears; only tools' own hashes stay (2026-11-07: "我们自己写的一套按内容哈希的缓存全部删掉", "是不是要严格禁止出现任何 sha256 / hash, 除非是工具本身自带的? 不要做任何无意义的", "sha256 要去清理").
7. A change recompiles only what it changes: stages are decoupled so an edit does not recompile everything (2026-11-07: "一定要耦合和重新编译? 不应该吧", "我觉得不应该这样重新编译这么多次, 你看看是不是能进一步解耦", "现在改动任何东西都不需要重新编译吧?").
8. A verifier change reloads only the programs it can change (2026-11-07: "verifier 改了也不需要重新加载所有的, 先确保能跑").
9. No private Workspace or private build or compile directory for a lane (2026-11-07: "要写进去禁止 lane 创建每个 lane 私有的 workspace 或者编译目录对吧").
10. Two Workspaces work on different lines that need no synchronization: will on the whole-image pipeline, phobos-vt on the runtime and use cases (2026-11-07: "另外一个 workspace应该并行搞一个不太一样的, 这样不需要两边同步?").
11. The operator's requirements are recorded explicitly (2026-11-07: "我的要求要明确记录"): verbatim in docs/user-instruction.md, as a numbered requirement here, and as a rule in AGENTS.md.

## Directory layout

```
kernel/            pinned Linux fork, a submodule
configs/           rungs/<name>.toml plus the Kconfig fragments they name
tools/
  __main__.py      the one command line
  common.py        the few helpers the standard library lacks
  toolchain/       one CMake project for every tool we compile; path(name) locates any tool
  pipeline/        the stages, stage keys and receipts
  store/           content-addressed outputs and garbage collection
  jobs/            thin wrapper over Pueue: submit, job start, resource rules, wake-up
  guest/           the one KVM launcher
  compiler/        source to BPF objects: passes, plugins, backend (was tools/componentizer)
  image/           export, placement, link into the boot image (was tools/aot)
  measure/         six numbers, class table, function table (was tools/eval)
runtime/           loaders, entry links, scoped versions, workload interfaces
workloads/         BusyBox, block, network, filesystem and application workloads, in one place
tests/             host tests (at most 300) and the function checks
verifier/          standalone checks and proofs of concept; nothing outside uses it
docs/              living documents; design/, measurement.md, testing.md, code-map.md, function-status.md
experiments/<name>/  analysis and small CSV for results that matter, plus scripts only that experiment needs
archive/           historical documents and experiments, skipped by ordinary searches
formal/            Lean models and proofs
```

`scripts/` folds into `tools/toolchain` and `tools/pipeline`. Inside `tools/compiler`, the flat piles (`idioms` 341 files, `native_set` 257, `plan` 164) are grouped by job, and `docs/code-map.md` lists each module under its job, so one search finds it.

Outside the repository:

```
/workspaces/store/        immutable stage outputs, one writer per key
/var/tmp/ebpfos/<job>/    scratch of one job, removed when it ends
```

`/workspaces/*-inputs` are retired. Accepted cohorts that must stay are imported into the store.

## The pipeline

| Stage | Input | Output | Today |
|---|---|---|---|
| `toolchain` | container image, CMake project, compiler sources | every tool, by name | `compile_pass`, `whole_kernel/build*.sh`, `tests/toolchain.py` |
| `config` | rung file, kernel commit | `kernel.config` | `tools/aot/rung.py` |
| `native` | config, kernel | native image, optimized IR, BTF, source modules | `tools/aot/build.py --native-only` |
| `source` | native output, toolchain | one lowered unit per function | `whole-kernel compile-source` |
| `corpus` | source | packaged objects | `census.py` |
| `bind` | corpus, native image | bound objects, pools | `prepare_image_inputs.py`, `constant_pools.py` |
| `export` (check A) | bound objects, matching engine | JIT objects and per-function tier, in KVM | `census_export.py`, `runtime/aot/image_export.c` |
| `link` | export, native inputs | AOT image | `tools/aot/link.py`, `ld.py` |
| `boot` (check B) | native and AOT images, workloads | paired workload comparison | `tools/aot/rung.py`, function checks |
| `measure` | all of the above | six numbers, failure table by class | `tools/eval/measure.py` |

`python3 -m tools.eval measure --rung 01-minimal` already drives most of this as one command. It is the base: its steps become these stages, and other routes move onto it or are removed.

**Building with mature tools.** The two expensive stages compute no keys and keep no store of ours (operator, 2026-11-06: "干嘛要自己做一大堆编译链路和 key? 呼吁用现有的成熟工具?").
- `native` is a plain Kbuild build. ed577d8dd8 keeps Source identities stable across kernel roots, so an unchanged function restores from the unit store; nothing more is added to the build. There is no store ledger and no store cap: the queue checks memory and disk once before a job, and GC removes old outputs. Self-made holds (guest-memory waits, per-job address-space limits, fixed build-step timeouts) are removed; the guest boot watchdog stays (operator, 2026-11-06: "别的莫名其妙的检查啥的都清理掉吧?").
- `source` keeps the existing unit store: each unit is keyed by its bytes and its passes, so with fixed build places an unchanged function restores and a pass change reruns only its stage. Nothing more is built around it (operator, 2026-11-06: "就不能正常编译吗? 别那么复杂?", "功能最优先?").

**Stage key.** For the small later stages that still use our store (`bind`, `export`, `link`): the hash of the stage name, the code that implements it, its configuration, the tools it actually uses and the digests of the input files it actually reads. It does not inherit upstream keys, so a rebuilt stage with an unchanged output stops the rebuild there. Numeric addresses bind late, in `bind` and `link`. `export` is keyed by the exact engine: its kernel build, configuration, BTF and guest target. `link` takes the export's digest as input, so a mismatched pair cannot be assembled; no check is needed.

**One checkout.** A job builds the shared checkout as it stands when the job starts; there is no exported source, snapshot or worktree (operator, 2026-11-11). A lane commits before it submits, so the job builds committed code; another lane's uncommitted edit can still reach a job, so lanes keep edits short and commit them.

**Atomic outputs.** A stage writes into a temporary directory, then a checksummed manifest, then renames it into the store under a per-key lock. An interrupted job leaves nothing under the key; its leftovers are removed on restart.

**One build per key.** Every lane uses the same stage outputs from the store. A request for a key already being built waits for that build under the per-key lock and then reuses it. No lane compiles a private Source; a lane whose kernel or compiler differs gets a different key and still reuses every unit that did not change (operator, 2026-11-05: "禁止这样. 编译是不是有 lock? 全部共享一份编译?").

**Receipts.** Each stage writes `receipt.json` with its output: key, commits, inputs, tools, command, start and end, exit status, first failure, what it covered and what it excluded. `function-table` and `measure` read only these.

**Build outputs and trials differ.** Compiled artifacts are cached. Boot comparisons and timings are observations: each trial is fresh, with its own identity, repetition count, host conditions and paired order, and is never answered from the cache.

**One version.** The repository main, the kernel commit it pins and the toolchain key are the only version. A pass is recorded against that version, and a change builds on the version that last ran through (operator, 2026-11-05: "最后只留下一个版本, 并且明确记录禁止很多版本 ... 重点是之前跑通的是什么版本, 要在这个上面改").

**A lane's experiment** uses the same stages with changed inputs, each a tracked argument: kernel patch, compiler change, runtime change, engine, compiler flags, workload, measurement settings, or a function list. A focused replay computes only what those functions need. It shares everything unchanged. There is no second recipe for an experiment.

## The toolchain

We do not write a builder. `.devcontainer/Dockerfile` pins what comes from outside: LLVM and Clang 18.1.3, CMake, Ninja, pahole, and Pueue by version and checksum. Everything we compile ourselves (passes, plugins, helpers, the modified BPF target) is one CMake project, grown from the existing `tools/componentizer/whole_kernel/llvm_bpf/CMakeLists.txt` and built with Ninja. libbpf and bpftool come from the pinned kernel tree (`make bpftool`), and BusyBox from a pinned source with its own Makefile. Ninja decides what to rebuild from its own dependency files, and ccache makes a new snapshot's build cheap; we compute no tool keys ourselves (operator, 2026-11-06: "工具链干嘛不是用成熟的? 我们自己做有必要吗? 实在不行用 make?"). `python3 -m tools toolchain` runs that build in the store. Code gets a tool only through `toolchain.path("name")`. Tests use the same tools as production. Nothing else compiles a pass or plugin or calls `llvm-config`.

## The command line

```
python3 -m tools toolchain
python3 -m tools build <rung> [--to STAGE] [--kernel-patch P] [--functions FILE]
python3 -m tools test [host | function] [-k EXPR]
python3 -m tools measure <rung>
python3 -m tools status
python3 -m tools run <workload> --image KEY
python3 -m tools gc
```

`make test` and `make` forward to it. The 85 `tools.eval` commands and the `tools/compiler.py` areas become library functions behind these verbs, or move to `archive/`. Configuration comes from the rung file and arguments. The `EBPFOS_*` variables go.

## The queue

Every verb that uses real resources (`toolchain`, `build`, `test function`, `measure`, `run`) submits a job to one executor and returns. During migration the old commands forward to it.

The executor is Pueue. `tools/jobs` is a thin wrapper around it, not a job system. It is not named `queue`, because `tools/` on an import path would then shadow the standard library module.

- Pueue keeps the queue on disk, so it survives a container restart. At daemon start the wrapper requeues a job that was running.
- **Heavy** (a whole-image stage or more than 8 GB): Pueue group `heavy`, limit two, in priority order, so that a compile stage can run beside a KVM stage. Each still waits for the memory and disk it needs before doing any work. Priority is the operator's: the use cases, then the next unfinished rung, then the rest.
- **Light** (a focused replay under 2 GB): group `light`, with a fixed limit. A timing trial runs in `heavy` with `light` paused.
- A job's key is its stage key. A key already queued is not submitted twice, and a key already in the store ends at once with no work.
- Memory, disk and scratch rules live in the wrapper and nowhere else. Before it does any work, a job waits until the memory and disk it needs are free, which also counts jobs started on the old path. These rules replace the memory rule in AGENTS.md, the 15 GB rule, vol-throttle and the lock file.
- When a job ends, Pueue's callback writes its receipt and wakes the lane that submitted it. A lane ends its turn after submitting.
- A second machine, if there is one, runs its own daemon and the wrapper chooses between them. Nothing else changes.

## Tests and results

- Function checks read images from the store by key. They do not name paths.
- `docs/function-status.md` is generated from receipts. Nobody edits it.
- `experiments/<name>/` gets an analysis only when a result changes a function row or a paper number.
- Raw output lives with its stage in the store. Garbage collection pins accepted cohorts, whatever a paper number cites, and everything a queued or running job needs, and removes the rest oldest first under a fixed budget.

## Git

One helper, `python3 -m tools publish PATHS`, commits only the named paths with a private index and pushes, one publisher at a time. It updates those paths in the shared worktree only where they have no other lane's edit. This ends lanes reading stale files after another lane's commit without overwriting anyone's work.

## Migration

The risk is weeks of infrastructure before the 2026-11-22 freeze, so value comes first and moves come late. Each step ends with its acceptance. Jobs already running finish on the old path, and their accepted results are imported.

1. **Queue around the existing command.** `measure --rung` runs through Pueue from the shared checkout, with durable jobs and one set of resource rules. Accepted when rung 1 runs this way, survives a killed worker, and a lane is woken at the end with no polling. From here on, no lane starts a heavy job outside the queue.
2. **Store.** Stage outputs and unit-level reuse on the store. Accepted when rung 1 A and B pass from one command on an empty store, and running it again finishes in under a minute with no work done.
3. **Toolchain.** One CMake project builds every tool we compile, once. Accepted when each current tool comes from it and the rung 1 tests pass with those tools.
4. **All rungs.** Rung files for 1 to 6 on the same path, each with its check coverage recorded. Accepted when each runs from one command, with new numbers and a failure table by class from `measure`. This is the re-measure after the deleted checks.
5. **Experiments.** Focused replays and the two use cases run on this path. `/workspaces/*-inputs` stop growing.
6. **Move.** One short window with lanes quiet: `git mv` into the layout above, paths updated in the same commit.
7. **Remove.** Old commands, routes and `EBPFOS_` variables go once their consumers have moved and been run on the new path. `/workspaces/*-inputs` are removed.

Steps 1 and 2 are the priority. Steps 6 and 7 may follow the freeze if steps 1 to 5 use the time.

## Clean-up of 2026-11-19 (operator: "测试框架整理好了吗? 有没有代码混乱", "有混乱先清理")

At 17:38 the coordinator assigned the remaining shared build-entry scripts
to USECASE and census/export/live scripts to KOPS. The completed entry slice
uses one orchestration make per pipeline invocation, including retained
readers; Kbuild/unit/helper submakes retain parallel production. The old
46-line step loop remains byte-identical in archive, with its live path a
three-line delegate. The thirteen-file production scope is 2,029 -> 2,102
lines (including the extended stage/memory profiler); existing test support
adds 37 lines, zero public test items. This is entry deduplication, not an
overall line reduction. Queue1608 passes three focused host items in 11.12
seconds after its dry run. The pre-edit 01-minimal image/census/live previews
return zero (3/56/77 lines); after previews return zero (75/49/75). They differ
by the expanded image graph, removed nested dispatch and duplicate BTF/unit
calls, and profiler finalization. Remaining leaf arguments/order match the
supplemental historical graph expansion; no raw byte-equality claim is made.
Four image/ELF sizes/timestamps and generated index/stages/config stay equal.
No image is built by these controls. Exact scope, differences and failed
fixtures are in experiments/testclean/build-entry-cleanup-20261119.json.
KOPS's separate five-file census/live scope at `7224081b87` is 2,497 -> 2,495 lines: five
input selectors become one shared implementation; checkpoint CSV and four
binary JSON reads reuse existing helpers. No new tests/support are added.
Queue1027 passes three host items in 1.84 seconds; retained 1,770-row CSV
serialization matches all 351,392 published bytes. Its own pre/post previews
remain byte-identical (3/47/72 lines), before USECASE's entry changes.
experiments/testclean/census-live-cleanup-20261119.json records that scope;
The subsequent census-cancellation correction at `b1adb52489` adds five
production lines, taking that scope to 2,500; existing test support adds 49
lines, with zero new public items. Its focused control first fails queue1028,
then passes queues1029/1030 (3.70/5.80 seconds). Normal load commands stay;
these are controlled host processes, not real guest or signal-handler proof.
Its later previews include the shared entry change and all return zero;
their old/new 3/70,47/37,72/70-line outputs intentionally differ. Those
snapshots precede USECASE's final option-forwarding commit and use a distinct
dry-run command context; their differences are retained, not equality passes.
The earlier CMake slice remains 1,737 -> 1,399 live lines. Frozen compiler,
kernel, measurement definitions and benchmark settings stay unchanged.

The later mixed-reader repair at `f55ef4e0c7` prevents a helper goal beside
retained verification from selecting Source compilation. Normal explicit
Source stages still use the producer graph. Production adds one line and
existing test support adds thirteen: entry-slice totals are now 2,029 ->
2,103 production lines, fifty support lines added, zero public items added.
Queue1612 reproduces the dependency error; queue1613 exposes an up-to-date
test-fixture expectation, corrected by `d4515a5744`. Queue1614 passes the
existing item in 11.46 seconds. Fresh pre/post 01-minimal image/census/live
previews match byte-for-byte (75/49/75 lines), while the mixed-reader preview
removes the unintended producer work (48 -> 31 lines). All seven image/config/
generated-artifact size/timestamp observations stay equal. No real Linux
kernel/image build or guest runs. The existing node includes installed-clang
C/assembly/LLVM fixtures, extraction, and shared SDK incremental CMake/Ninja
checks/installation; SDK rebuild activity was not separately recorded. This
also corrects earlier blanket no-compiler wording for that node.
experiments/testclean/retained-mixed-entry-20261119.json records
this follow-up and its limits; the earlier entry/cleanup cuts stay historical.

Ended at 14:00 UTC by the coordinator, with the five items named at 07:00. Counts measured by the coordinator; the 11-05 baseline is in "Problem" above.

| Measure | Before (11-18 or 11-19 07:00) | After (11-19 13:40) |
|---|---:|---:|
| Image build routes | 3 | 1: tree.mk `image`; pipeline_run.sh calls it, and rung.py is a library |
| Guest argv builders | 8 | 3; 13 of 14 live launchers go through tools/kvm_guest |
| Experiment entries that are real folders | 56 | 28; the 22 uncited folders and experiments/proto went to archive with pointers |
| Test files (live, not archive) | 295 with archive | 261 live; one make test, 331 collected, 289 of 290 host tests passing on 11-19 07:51 |
| Distinct EBPFOS_* variables outside archive | 227 | 201 |
| write_if_changed temp files left in the tree | 9,861,751 (0.7 GB) | 0, with a regression test |
| Lines in tools, runtime and experiments (py, c, cpp, h, sh, mk) | 356,797 (11-18) | 364,747 |

The line count rose: the clean-up added controls, tests and records while it moved code. The operator's 11-05 target (70 percent less duplicated framework code) is still open, and it is taken up after the write-ups.

Build-script cleanup resumed on 11-19 at the operator's instruction
"编译脚本也需要整理清理". KOPS's scoped baseline at `193130b1c3` is
1,737 lines across seven Python/CMake source files: the toolchain package's
six source files and the modified BPF project's CMakeLists.txt. Moving the
unused 335-line migration diagnostic to `archive/tools/toolchain/compare.py`
leaves six live source files and 1,402 lines; all 335 archived lines stay.
The standalone diagnostic entry retires (two Python module CLIs become one
toolchain package CLI, also dispatched by `python3 -m tools toolchain`).
Current configure/build command constructors remain one each. The count
excludes README pointers and does not claim a global 70 percent reduction.
Before any build-script change, the 01-minimal `image`, `verified-census`
and `live` dry runs all returned zero; the 3/47/72-line outputs are retained
under the shared tree's `raw/build-cleanup-cmake-20261119/before/`.
After the CMake recipe cleanup at `fec0844735`, those same three dry runs
return zero and match the saved outputs byte-for-byte. Two field-authority
object-copy recipe templates become one loop, retaining two targets and their
original copy commands, output paths, dependencies and order. Removing the
unconditional `if(TRUE)` wrapper takes the six live source files to 1,399
lines (338 fewer live lines than the scoped baseline; 335 retained in archive).
The existing host test gains 31 support lines and no new test item. Queue1016
passes in 1.17 seconds, including real `cmake -P` expansion with recording
commands; no full project configuration, compilation or guest occurs. The
Python configure/build argument controls still intercept their processes.
`experiments/testclean/cmake-cleanup-20261119.json` records exact counts and
raw paths. Standard CMake parallel and ccache child protocols remain: the
explicit `--jobs` argument already selects the former, including nested
pahole builds. Neither compiler implementation nor measurement settings change.
The follow-up `211002dd42` explicitly supplies empty C/C++ launcher values
when ccache is absent, preventing the stale cached launcher failure reported
on 11-16. Owned live source remains 1,399 lines; the existing host control
adds five support lines (36 total for this cleanup). Queue1017 passes in
1.20 seconds with actual configure/build processes intercepted. The three
dry-run outputs under `after-launcher/` still match the original baseline
byte-for-byte. The current shared cache was already empty; no active blocked
build or compiled-image result is claimed.

The separate retired-baseline cleanup at `35058237c2` moves all five original
Python wrappers to `archive/tools/eval/baselines/`, retaining 509 original
lines byte-for-byte. Three live modules keep their unchanged report functions
(509 to 127 scoped lines); the current registry exposes only `baseline summary`
both before and after. Test support adds 53 lines, so the live Python reduction
including support is 329 lines. Scoped literal `os.environ` occurrences fall
from 10 to zero because their build branches had no current caller; no live
EBPFOS selector or standard protocol elsewhere is removed. Queue1019 passes
in 3.20 seconds, comparing ten report outputs from synthetic input byte-for-byte
against the archived functions. The historical raw is unavailable on will;
this is not a remeasurement of timing. C/C++ fixtures, configs, resource choices,
measurement definitions and all raw stay. Counts and limits are in
`experiments/testclean/baseline-wrapper-cleanup-20261119.json`; no global
70 percent reduction follows from this scoped archival.
After this source change, the three parallel 01-minimal dry runs still return
zero and match the original before outputs byte-for-byte, without normalization
(`raw/build-cleanup-cmake-20261119/after-baseline-wrappers/`). No image is built
by these command-expansion checks.

The unregistered whole-image parser/watch entry is separately archived in
`28cf8b1725`: `tools/eval/whole_image/run.py` shrinks from 1,761 to 1,644
lines. Its original 114-line entry body and argparse import stay in an
118-line historical fragment. Every other module node is unchanged; no test
support or public test item is added. Queue1020 passes in 1.16 seconds with
actual builds intercepted, and eight old/current stage-recipe combinations
match in read-only inspection. The outer `image` dry-run matches the original
baseline. The stage graph is not regenerated: units.mk names this module as a
metadata prerequisite, so the next normal build can revisit that edge. This
is not a compiler-stage change or a compiled-image result. Detailed scope and
limits are in `experiments/testclean/whole-image-entry-cleanup-20261119.json`.

The old unregistered census-supervisor entry is also archived in `2610a1c241`.
`open_image_watch.py` keeps all receipt/report helpers and module values,
shrinking from 309 to 219 lines; the 88-line entry body stays unchanged in a
92-line historical fragment. No test/support source or public item is added.
Queue1021 passes the existing host I/O item in 3.11 seconds, with synthetic
inputs and intercepted processes. The outer image dry-run matches the original
baseline; no supervisor, collector, compiler or guest runs. This scope excludes
USECASE's preceding class-builder archival and retained terminal-authority
reader work. Counts and limits are in
`experiments/testclean/census-supervisor-entry-cleanup-20261119.json`.
