# A shared helper search path selected the wrong audit module

The [October27 completed WK census and CSVs](../../../experiments/wk-whole-kernel/link-census/20261026T031352Z/analysis.md) repeats this after all 3,000 entry attempts: a cached private tools package redirects the final headline reader to a snapshot with no current.csv. The worker exits1 after retaining 1,997 checked bindings and both frozen tables. Explicit source-file loading for the tier projector and headline helper repairs reporting without repeating a guest. The ten existing tier tables stay byte-identical over all 20,965 originals and both complete 3,707/1,465 frozen lists. A poisoned-module host control reproduces the old failure and passes the selected repair; the original traceback and host recovery remain raw, separate from the three actual runtime failures.

The [October19 Git policy study](../../../archive/experiments/eval/git-mmap-agent-20261019/analysis.md)
repeats the basename collision after one successful counted KVM boot. Adding
WK helpers to sys.path makes `from report import readback` select the census
report.py,which has no such reader. An explicit file-scoped import repairs
the saved-archive readback without repeating the guest or changing either
loaded graph. [Setup refusals](../../../archive/experiments/eval/git-mmap-agent-20261019/setup-refusals.csv)
retain both this post-KVM host error and earlier backend CLI output-option
refusals;those host failures are not verifier rejections oradditional boots.

An orchestration import can select another workstream's module without a syntax error. The resulting host-report failure must remain separate from already completed guest loads. Explicit helper loading protects the observed report-layout mismatch without changing compiler or verifier behavior. [Control](../../../experiments/proto/archive/loops/loop-counter-direction/analysis.md).

## What happened

On 2026-10-10 commit `eed4da38` records the import failure and correction.

The [counter-direction prototype](../../../experiments/proto/archive/loops/loop-counter-direction/analysis.md)
finished all eight stock KVM loads and 32,768 matching native comparisons,
then host postprocessing raised `FileNotFoundError` for `summary.json.gz`.
The guest archive and prototype's `results.json.gz` were already complete
under `results/proto-loop-counter-direction-20261010/`.

U's 2026-10-10 scoped replay, [b8dccdc7](https://github.com/eunomia-bpf/ebpfos/commit/b8dccdc7), encountered a related host collision: after
symlinking LLVM plugins into its script directory, Python selected `types.so`
instead of its standard-library `types` module, failing with
`ImportError: dynamic module does not define module export function (PyInit_types)`.
The same replay with `python3 -P` completed; only the unsafe script-directory
search entry was removed. No compiler/verifier behavior changed and no guest
was launched by the failed import. [Analysis/CSV](../../../archive/experiments/u-imports/subtraction-loops-20261010.md),
raw `results/u-subtraction-loops-20261010.tar.gz:stdlib-shadowing.log`.
The IMAGE source-command fixture repeats this when its executable sits beside
the plugins. Its standard-library-only process uses isolated Python; the failed
import remains in `results/rung1-minimal/streamed-source-unit.log`.

The [October13 callback repair](../../../archive/experiments/u-imports/callback-buffer-regression-20261013.md)
hits the same `PyInit_types` error when its private commit script runs beside
the LLVM `types.so` plugin. The import fails before staging or a guest call;
`python3 -I` runs that standard-library-only script successfully. The completed
KVM results remain unchanged. Keep orchestration imports isolated from compiler
plugin directories; this is the same search-path trap, not a new verifier stop.

WK's [open-boundary scoped restart/repair CSV](../../../archive/history/wk-runs/wk-busybox-open-scoped-20261014.md)
repeats this on October 14. The initial controller starts before `types.so`
exists; restarting it beside the completed compiler tools selects that LLVM
plugin as Python's standard-library module and stops at `PyInit_types` before
orchestration. `python3 -P` starts the same repaired controller, reusing its
frozen preparation and stage caches. The failed import adds no compiler or
caller KVM verdict. Raw startup log and corrected launch command remain under
`results/wk-busybox-open-scope-20261014/`.

The [October14 embedded-storage check/CSV](../../../archive/experiments/u-imports/member-storage-20261014/analysis.md) repeats the same collision in a private commit helper beside `types.so`. The import fails before staging; `python3 -P` publishes the already verified change successfully. No compiler or guest is rerun for that host recovery. `results/u-member-storage-20261014/host-publication.json.gz` records both commands and outcomes.

The [ignored scalar return check/CSVs](../../../experiments/p-asm-files/discarded-native-result-20261014.md)
repeats `PyInit_types` when its family runner sits beside `types.so`. The failure
precedes its guest; `python3 -P` runs the same8,192-pair ABI family successfully.
Compressed `results/p-discarded-native-result-20261014/launch-shadowing.log.gz`
retains the reproduced startup failure; no caller admission follows.

## Root cause

The runner prepended `tools/eval/whole_image/` to `sys.path` to import
its transport helpers, then imported `audit` by name. That selected WK's
`audit.py`, which expects WK's report layout, instead of the prototype's
local `audit.py`. Byte compilation did not detect the runtime lookup error.
No whole-image batch ran; the erroneous call only tried to read a report.

## Options and trade-offs

Changing the global search path is convenient but redirects unrelated imports. Loading the intended helper explicitly costs a little orchestration and keeps local audit lookup intact. Re-running unchanged guests would duplicate work; auditing their saved archive repairs the report while retaining execution evidence. These choices preserve Linux, stock verification and product performance; they fit the design's measurement requirement. [Design](../../design.md), [runner](../../experiments/proto/archive/loops/loop-counter-direction/run.py).

The repair loads the shared helper file explicitly with `importlib.util`
without changing module lookup for local imports. The preceding
[counter-width runner](../../experiments/proto/archive/loops/loop-counter-width/run.py)
had the same newly introduced pattern and was repaired too. Its original
measurements had used the local audit directly; no prior KVM result is
reclassified. Both repaired runners' imported audits were invoked against
their saved archives, and final/original sources and recovery observations
remain compressed. No guest program changed or guest run was repeated.

## Decision and rule location

The [direction runner](../../experiments/proto/archive/loops/loop-counter-direction/run.py) and [width runner](../../experiments/proto/archive/loops/loop-counter-width/run.py) explicitly load the shared helper. This helper repair adds no product admission rule.

## Notice it early

The [October 12 void-boundary check/CSV](../../../archive/experiments/sc-static-calls/NATIVE-VOID-20261012.md)
repeats `PyInit_types` with the type plugin beside the scoped controller.
`python3 -P` repairs lookup before compiling selected originals. No guest
starts in that failed attempt; `callers-initial-failure.log.gz` is retained
under `results/sc-native-void-20261012/`.

Import search order can change which report code runs without a syntax
error. Load the intended shared helper explicitly and validate the actual
postprocessing path against the saved observations. A host report failure
does not turn successful guest loads into verifier rejections. This lookup
collision differs from [duplicate main-module state](../../../archive/lessons/python-main-module-state.md).

## Related lessons

The [October 11 memory-inlining screen](../../../experiments/v-verifier/MEMORY-INLINE-SCREEN-20261011.md)
repeats `PyInit_types` when `types.so` shares the scoped script directory.
`python3 -I` repairs the lookup before the explicitly selected WK helper is
imported. Its failed import launches no compiler or guest; raw
`results/v-memory-inline-attribute-20261011.tar.gz` retains
`failed-scoped-lower-import.log` alongside the later scoped lowering.

Check binary/plugin names in the script directory too: `types.so` can shadow the standard library before the intended replay begins. The recorded `python3 -P` repair removes that unsafe search entry without changing product code or stock acceptance. Host import evidence remains separate from the later completed [subtraction-loop control](../../../archive/lessons/guarded-subtraction-loops.md).

[Loop direction](../../../archive/lessons/px2-loop-counter-direction.md), [IR function order](../../../archive/lessons/ir-function-order-reporting.md), [Python main-module state](../../../archive/lessons/python-main-module-state.md), [guest output attribution](../../../archive/lessons/interleaved-serial-records.md).

The [integer-field ABI diagnostic/CSV](../../../experiments/v-verifier/INTEGER-FIELD-OBSERVATIONS-20261010.md)
repeated `PyInit_types` before launching a guest. Moving its orchestration
script outside the frozen-plugin directory repaired the import; the failed
host diagnostic remains as `shadowing-import.log` in its compressed raw.

The 2026-10-11 [object-argument replay](../../../archive/experiments/u-imports/typed-object-arguments-20261011.md)
again placed `types.so` beside its orchestration script, causing `PyInit_types`
before a guest launch. Running the script through standard input from the
repository root repaired module lookup. The recorded focused recipe and guest
commands retain the separate host failure; no product import path changed.
Raw: `results/u-typed-object-arguments-20261011/`.

The [padded scalar union replay/CSV](../../../archive/experiments/u-imports/percpu-union-storage-20261011.md)
repeated `PyInit_types` with `types.so` beside its scoped script. `python3 -P`
repaired lookup before the completed KVM load/read controls. Raw retains the
failed import and corrected recipe under
`results/u-percpu-union-storage-20261011/focused/`; no compiler/runtime rule
or verifier result comes from that host failure.

## Sized-buffer recurrence, 2026-10-12

[Sized-buffer controls/CSV](../../../experiments/v-verifier/BUFFER-CONTRACT-20261012.md) repeats `types.so` shadowing Python’s standard `types` module before a guest launches. Moving the controller into an orchestration subdirectory fixes lookup. The failed import is retained alongside the completed guest controls.

The October 13 [Forwarded buffers/CSV](../../../experiments/v-verifier/FORWARDED-BUFFERS-20261013.md) again places `types.so` beside the scoped controller, causing `PyInit_types` before preparation. `python3 -P` repairs lookup; compressed preparation notes identify this terminal-only failure separately from the completed guests.

The [IRQ frame controls/CSVs](../../../experiments/p-asm-files/irq-family-20261013.md)
repeat `PyInit_types` before any guest: the freshly built `types.so` sits beside
the controller. Naming the plugins `btf-types-candidate.so` and
`btf-types-control.so` restores standard-library lookup. The failed import is
retained in `results/p-irq-family-20261013/python-shadow-diagnostic.log.gz`;
28 host controls and both later owned KVM guests complete separately.

The [October 13 helper publication/CSV](../../../archive/experiments/sc-static-calls/STOCK-CPU-PUBLISHED-20261013.md)
again fails before publication because a sibling `types.so` shadows Python's
standard module. Renaming the plugin to `producer-types.so` preserves its
bytes and repairs lookup. The raw directory retains
`python-types-shadowing-refusal.log.gz` and the rename digest; compiler tests
already passed, and no guest or git mutation began in the failed import.

The October 13 [fixed native scalar effects/CSV](../../../experiments/p-asm-files/native-scalar-effects-20261013.md) repeats `PyInit_types` before its scoped controller imports: `types.so` shares the script directory. Renaming it to `native-types.so` fixes lookup. The compressed failure is retained in `results/p-native-scalar-effects-20261013/import-failure.log.gz`; no guest starts.

The [discarded-addressability check/CSV](../../../archive/experiments/sc-static-calls/DISCARDED-ADDRESSABILITY-20261013.md)
repeats this collision when its publication script shares the plugin directory.
The import fails before staging; isolated Python imports succeed. Run this
standard-library-only publication script with `python3 -I`. The compressed
raw retains the failure and isolated-import control; compiler results are
unchanged and no guest starts.

## SC scoped-controller recurrence, 2026-10-14

The [unit-initializer replay/CSV](../../../archive/experiments/sc-static-calls/UNIT-INITIALIZER-WITNESSES-20261014.md) again starts a Python controller beside LLVM `types.so` and stops at `PyInit_types` before compilation. Renaming the private candidate plugin to `types-candidate.so` removes the collision; the frozen WK plugin stays in its tool directory. Raw recipes and subsequent scoped outcomes are in `results/sc-unit-initializer-witnesses-20261014/scoped-evidence.tar.gz`. This import failure supplies no guest verdict.

The [V scalar-result check/CSV](../../../experiments/v-verifier/NATIVE-SCALAR-RESULTS-20261014.md) repeats `PyInit_types` before orchestration; `python3 -P` starts the same controller. `python-shadowing.log.gz` in `results/v-native-scalar-results-20261014/checks.tar.gz` retains the refusal, which supplies no verifier result.

WK's [module checkpoint replay](../../../archive/history/wk-runs/wk-sched-compiler-refresh-20261015T074803Z/checkpoint-reporting.md) repeats report-name shadowing: the scoped helper directory took precedence over the whole-image directory, so `report.enrich_compiler_failures` imported the wrong `run.py` and could not find `message`. Keeping the whole-image helper directory first repairs the real saved827-function replay and the final-result path. Nine host controls pass, including refusal of an826-function prefix; before/after logs and the report-only reload receipt are retained. The active compiler child and verifier inputs are unchanged.

The [October15 nested BusyBox build launch/controls](../../../archive/history/wk-runs/wk-busybox-open-scope-20261015T085237Z.md) exposes a related path assumption: a frozen controller inferred repository root with `parents[2]`, but moving the compiler build one level deeper made that root `.build`; `hub_sources` then failed to import before any compiler or guest. Keep the frozen controller at its established workstream-root depth while nesting generated compiler artifacts. The same source passes a real `--help` import/argument-parser control; nine serialized-launch controls pass. Failed startup and corrected command/PID remain under the cited run. Controller placement changes no compiler input, verifier rule or admission.

The [October15 constant/packet check](../../../experiments/p-asm-files/constant-packets-20261015.md) repeats the private publisher collision with LLVM types.so. The import fails before staging; python3 -P publishes the same verified products. Raw: results/p-constant-packet-20261015/publication-shadowing.log.gz.

The [bound object-consumer group/CSVs](../../../archive/experiments/u-imports/bound-object-consumers-20261015/analysis.md) repeats PyInit_types when the final scoped controller shares its directory with a diagnostic LLVM types.so. The import stops before any KVM boot. Renaming that diagnostic plugin and launching the unchanged controller with python3 -P repairs lookup; only the subsequent complete guest supplies final ODR-form verdicts. Raw initial import and final commands remain under results/u-native-members-20261015/.

The [module-boundary publication/CSVs](../../../archive/experiments/p-asm-files/module-native-boundary-20261016/analysis.md)
repeats `PyInit_types` on October16 before staging. The private commit helper
sits beside its LLVM `types.so`; `python3 -P` removes that unsafe search entry.
Raw `results/p-module-native-boundary-20261016/publication-import.log.gz`
retains the failure and the check confirms foreign staging is unchanged.

The [WK native preparation replay/CSV](../../../archive/history/wk-runs/wk-sched-compiler-refresh-20261016T051102Z/native-call-sites.md)
also starts its first helper before `types.so` exists, then encounters
`PyInit_types` when rerun beside the completed plugin. The negative import
control is retained as `native-call-sites-readback/unsafe-import-control.log.gz`
under that run; `python3 -P` removes the unsafe script-directory lookup.
The import failure precedes any compiler/KVM call in that attempt.

The [October16 RT arrival readback/CSV](../../../archive/history/wk-runs/wk-runtime-progress-20261015/arrivals-readback.md)
also shows the converse safe-path constraint: python3 -P removes the script's
sibling search entry, so arrivals_review.py cannot import machine_code even
for --help. The report wrapper explicitly adds the RT helper directory while
retaining -P; all13 saved-result tables then reproduce. This is a report-only
lookup repair, not a compiler/verifier refusal or a new guest run. The negative
import output, explicit wrapper and successful replay are compressed under
results/wk-vfs-core-once-20261016T063735Z/rt-arrivals-readback/.

## Archived reader filename context (October16 provider replay)

WK's [184-entry provider replay](../../../archive/history/wk-runs/wk-runtime-progress-20261015/provider-readback.md) initially runs the frozen reader from a private `.build/` location. Its `__file__.parents[2]` lookup then seeks the cohort under `.build/docs/history/` and fails before extraction; `python3 -P` alone cannot preserve relative resource roots. `results/wk-vfs-core-once-20261016T063735Z/rt-provider-readback/initial-depth-primary-replay.log.gz` retains the failure. Executing the same archived bytes with their original filename context and an explicit sibling-helper search path reproduces42 published-column tables (41 byte-identical; one adds two columns). The frozen reader uses saved native disassemblies, not an assumed matching current ELF; no dirty live reader is executed and no compiler or guest reruns. Preserve both import paths and filename-relative resource context when relocating orchestration code.


The October16 [bulk scalar-load publication](../../../archive/experiments/p-asm-files/native-field-bulk-20261016/diagnostics.csv) repeats `PyInit_types` before staging because its private helper sits beside LLVM `types.so`. `python3 -P` publishes the already verified step; no compiler or guest is rerun. Both host publication logs are compressed under `results/p-native-field-bulk-20261016/`.

The [October18 scheduled WK epoch](../../../experiments/wk-whole-kernel/open-image/wk-open-image-20261018T152115Z/analysis.md) repeats the converse safe-path trap:the adopted supervisor spends twelve hours without importing its sibling publisher,then python -P omits that helper directory at the first scheduled launch. It disappears after the initial manifest/analysis but before a controller PID;the original traceback is unavailable. A fresh safe-path frozen-source reproducer fails with ModuleNotFoundError(publication),while the explicit trusted repository helper path passes. Eleven controls include a fresh interpreter rather than unittest discovery alone. Resume the same recorded epoch andargv;do not create a second census or rerun an existing guest. Keep generated compiler/plugin directories excluded from Python import paths.

The October19 [pointer-entry controls/CSV](../../../archive/experiments/v-verifier/ENTRY-PROTOTYPES-20261019/setup.csv) repeat PyInit_types when a temporary host helper runs beside types.so. Moving that helper to /tmp restores the same20 CLI controls/4096 native-state pairs. The failed import precedes tests and adds no KVM verdict;raw transport-shadowing.log.gz remains separate.

The [October19 RQ2 initializer report](../../../archive/experiments/eval/overhead/scale-reg-not-init/analysis.md)
repeats the exact `types.so`/`PyInit_types` collision when a finalizer sits beside
its LLVM pass. The eight completed KVM runs are unaffected. `python3 -P`
replays all14 report tables and eight decoded roots from the same raw data;
[the setup extract](../../../archive/experiments/eval/overhead/scale-reg-not-init/setup-refusals.csv)
and compressed import failure remain separate from verifier outcomes.

The October24 result-register replay repeated the `run.py` collision after a preparation refusal inserted RT helpers ahead of WK. Loading the census instruction counter and classifier from their explicit source files binds the intended helpers even when a caller has already cached an RT module by basename. The failed host traceback remains in `results/p-record-result-20261024/after.log`; no guest verdict is inferred from that attempt.

The October29 A3b bisection setup repeated this with a new `tools/aot/bisect.py`: Kbuild ran the sibling `ld.py`, Python imported `random`, and `random` resolved its standard `bisect` import to that experiment runner. The resulting circular import stopped the host build before any guest. Rename the runner to `boot_bisect.py`; the raw traceback remains in `results/aotbisect-a3b/identity-build.log`. The repaired relink uses the captured native object and reaches boot-image compression. This setup failure is separate from the later native runtime-patch mismatch.
