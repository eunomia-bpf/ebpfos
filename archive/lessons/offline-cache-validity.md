# Experiment caches had to retain the actual stock evidence

An offline compiler/admission cache can save substantial repeated work, but must not reuse a verdict after the loaded code, real callees, verifier image or measurement protocol changed.

## What happened

The [rung-1 startup integration](../../experiments/aot/a3d/rung1/startup-source/analysis.md)
repeats input omission in the AOT packager's reuse path. An earlier successful
root object was returned even when a source provider map supplied a missing
callee; symbol-only refresh could also skip that input. The reuse path now
retains the source but runs full packaging and emission for supplied providers.
A real compiler control retains the old object and checks that the new object
contains the callee. Separate KVM guests export through the upstream JIT and
run the native and linked results with matching values. This supplies no full
rung result or coverage measurement.

The October16 [scheduler audit recovery/CSV](../history/wk-runs/wk-sched-compiler-refresh-20261016T084732Z/receipt-audit-recovery.md) finds12 archived successful receipts whose same-key shared cache entries were subsequently replaced by another lane's successful observations. JSON verdicts match; dynamic addresses in verifier text differ. Comparing raw bytes to the latest cache writer wrongly stops publication. The audit instead replays the retained raw triplets and their object-specific input bindings; the separate physical-object check retains all776 exact ELF/input bindings. A later host retry also exposes copied rejection evidence suppressing cross-load reconstruction, so derived evidence is cleared before replay. All stored named-body flags then reproduce, with0 additional compiler/KVM calls;49 host controls retain wrong-key, missing/duplicate, changed-verdict and unsupported-admission refusals. Both initial failures, all12 pairs and executed readers remain compressed in the cited raw run. P9 input keys and verifier semantics stay unchanged.

The [October 13 same-image rerun readback/CSV](../history/wk-runs/wk-20261013T132940Z-input-context.md)
retains identical canonical inputs and descriptor image, but the recorded
loader changes along with six compiler artifacts. Its full-object verdict key
and legacy lookups include the loader, so none of the preceding 17,250 load
receipts match this loader context. Expected prior-load reuse is zero; actual
current hits/misses remain pending. A same image alone cannot predict reuse.
The host readback compares recorded identities and hashes the current saved
loader, without compiling or loading an object, changing the key, or assigning
a causal admission delta.

The [hub controller/CSV](../history/wk-runs/wk-20261011T210138Z-hub-controller.md) exposes a retention boundary in a real host regression: the ordinary pruner's two completed manifests include any scope. Marking three small scopes whole-run complete deletes both older full manifests, even though hub checks cannot replace whole-image coverage. The controller therefore records scoped completion separately, outside that quota, and retains the latest two published scoped receipt sets. The same existing pruner then preserves both full manifests. Exact committed-source capture, real dependency hashes and full verifier recipes remain unchanged. The 250-test host log and before/after quota fixture are under `results/wk-20261011T210138Z/hub-board-baseline/`; no compiler/KVM is run by the fixture.

The October 11 [image-preparation context repair/CSV](../history/wk-runs/wk-20261011T210138Z-preparation-context.md) finds the same over-invalidation in terminal image preparation and source/driver commands. A real `account_system_time` preparation with its compiled callee misses when only an unconsumed image or loader-library recipe field changes. Exact-current-context legacy migration then restores its complete 246,296-byte ELF and ten original logs in four arms; consumed BTF/LLVM/IR/membership changes still miss, and full-ELF verifier keys still include the actual image, BTF, loader and guest protocol. The 17-trial host control runs no compiler/KVM and supplies no whole-image speedup or admission. All 236 host tests pass. Initial failures expose stale test expectations after already-committed changes: L1 reporting uses KVM rather than stock labels, and `loop-counts` first reaches optimization, so cache-prefix tests must locate the actual earliest loaded stage instead of assuming refinement. Initial output and before/after sources remain under `results/wk-20261011T210138Z/preparation-context/`; an additional passing suite excludes another lane's uncommitted runner hunk. The live watcher adopts the repair at its next boundary.

The [175901 guest-context readback/CSV](../history/wk-runs/wk-20261011T175901Z-guest-cache-context.md) finds an omitted input: U's actual four-CPU, 1,024-MiB regression guest and WK's unchanged four-CPU, 4,096-MiB guest have an identical `init_cea_offsets` ELF, image, loader and authority table, so the old verdict formula gives the same key. No incompatible receipt was imported or reused. Adding actual CPU/memory settings separates those keys; old exact-input receipts migrate only when the saved QEMU command confirms the requested machine. The real ready-gain receipt migrates once with all three raw members unchanged, then restores directly; 1-GiB/two-CPU requests remain cold. Missing/damaged commands also stay cold. Prior-source controls fail as expected; 232 final host controls pass. Raw: `results/wk-20261011T175901Z/guest-cache-context/`. This is host cache repair, zero new compiler/KVM calls or admission gain; live workers adopt it at their audited boundary. Same image/loader alone does not establish the same complete measurement protocol.

The October 11 [lowering-context control/CSV](../history/wk-runs/wk-20261011T175901Z-lowering-context.md) finds the same over-invalidation in terminal/prefix compilation and individual lowering commands: changing only the verifier image and loader's static library misses despite identical actual IR, BTF/settings, reached artifacts and LLVM. Removing those two unconsumed fields restores a saved real emission, deterministic refusal and lowering prefix exactly. Exact-current-context legacy receipts migrate only after existing blob validation, avoiding a cold rerun solely for the recipe cleanup. Changed descriptor settings/IR/tools/LLVM and full-image verifier keys still invalidate. The first isolated prefix observer forgot to import the referenced real blob; its failed source/log remain compressed before the corrected nine-trial receipt control. All 227 host controls pass; the 2.978712-second observer includes setup and establishes neither whole-image speedup nor admission. The active sole watcher remains on its frozen compiler wiring. Raw: `results/wk-20261011T175901Z/lowering-context/`.

The October 11 [undefined-symbol context control/CSV](../history/wk-runs/wk-20261011T145603Z-leaf-symbol-context.md) records unnecessary host-query invalidation across saved image/BTF contexts: the identical actual compiled ELF, tool and shared LLVM library triggered two `llvm-nm` processes. Restricting this query's key to its consumed inputs produces one query and one reuse, preserving both real unresolved callees and the original log without a second object. Shared-LLVM, tool and ELF changes still invalidate; failures stay uncached. All 209 current WK host controls pass. The initial additional load-key formula check used the symbol tool hash in the loader position; its records remain and corrected trials use the actual frozen loader. Symbol enumeration and admission consume different inputs: narrowing a host query does not permit reuse of a changed-image verdict. The two tiny host clocks establish no whole-image speedup or KVM admission; active workers are unchanged until the normal handoff.

The [direct-preparation context control/CSV](../history/wk-runs/wk-20261011T145603Z-direct-preparation-context.md) finds the same over-invalidation in terminal direct preparation: an already lowered unit, unchanged driver/source BTF/`llc` and shared LLVM miss solely after guest image/BTF changes. A saved real unit/ELF control changes those context fields while retaining exact output/log bytes; the original recipe misses, the narrowed direct-route recipe restores. Actual unit bytes include lowered guest bindings and still invalidate when changed. Image-route lowering keeps full context, and the actual-loader full-ELF load-key formula still changes. The initial formula omitted sysfs/field-authority protocol fields; retained original records and the corrected full current protocol check distinguish that observer omission from unchanged production load keys. Direct failure receipts retain unchecked own-body state; changed reached inputs and LLVM miss. All 213 WK host controls pass. Raw `results/wk-20261011T145603Z/direct-preparation-context/` retains the expected pre-fix failure, executed observer, real prepared ELF/logs and both source recipes. This offline controlled-context receipt test runs no compiler/KVM and establishes no containing-run speedup or admission gain; active workers adopt the fix at the next normal handoff.

[6243b3af](https://github.com/eunomia-bpf/ebpfos/commit/6243b3af), 2026-10-09, adds content-based stage and stock-load reuse. [WK history](../history/2026-10-10-wk-whole-kernel-rounds.md) records keys over actual inputs/binaries, real loaded ELF, image/BTF, loader and protocol; failed transient preparations are not reused. It preserves complete cached raw triplets and audits named successes and closure fixed points. Earlier shared-input changes in [canonical round notes](../history/m2-busybox-set-canonical-round-notes.md) invalidated 71 retry cases before codegen.

On 2026-10-10, a bounded control replayed 12 already prepared entries from the active `001808` snapshot: four closed leaves, four closed groups with real callees, and four open dependency graphs. The existing `assemble_all` workflow took 1.584 seconds with two workers, made zero compiler or KVM calls, and reproduced all 12 loaded ELF objects byte for byte. The control made any compiler cache miss fail immediately. [Measured objects/operations](../../results/wk-cache-preparation-controls-20261010/result.json.gz) and [compressed reproduction script](../../results/wk-cache-preparation-controls-20261010/control.py.gz) retain the evidence. This establishes reuse for those preparations; whole-image timing after a pass change still requires the queued replay. Generated control objects and intermediate units were removed.

A subsequent 512-entry stock checkpoint ran during full load preparation, using the same frozen load objects, image/BTF and loader. Its 494 cacheable raw triplets have independently checked parent-compatible object keys; 18 `ENOSPC` records remain uncached. [Checkpoint/audit](../../results/wk-early-stock-20261010T0144/summary.json.gz). Scoped blocker reporting now selects caller roots while retaining the full compilation inventory, so a compiled callee outside the cohort is not mislabeled missing. The regression test verifies that distinction; the full-report path is unchanged.

An unchanged full-inventory compilation restore on October 10 took 579.305 seconds with sixteen workers while the sole watcher prepared loads. All 21,322 outcomes matched the active `035509` snapshot: 13,875 compiled originals, 226 compiled auxiliaries and 7,221 nonemitting outcomes. Extraction and every reached lowering stage reused cache records, including 14,414 backend outcomes; the callback forbidding compiler execution was never reached. This is a measured host restore phase, not a changed-rule end-to-end latency or KVM admission result. The first diagnostic preflight used `limit=None` instead of the CLI's recorded `limit=0`, producing a different extraction key despite the same unbounded selection; the corrected caller reused the actual recipe. A second preflight encountered its own existing directory. Both failures preceded timing. Compressed table, executed script, failures and operation counts are under `results/wk-20261010T035509Z/warm-compile-reuse/`, cited in [its analysis and adjacent CSV](../history/wk-runs/wk-20261010T035509Z-compile-reuse.md).

The follow-up terminal-outcome control, [analysis and CSV](../history/wk-runs/wk-20261010T035509Z-terminal-reuse.md), restored the same 21,322 compilation outcomes in 168.256 seconds with sixteen workers, zero compiler/KVM calls and no per-stage restoration or symbol inspection. Importing existing outcomes took 119.678 seconds separately before timing. Every row matched, and an independent post-timing comparison matched all 14,101 objects and 14,101 typed units byte for byte. Raw is `results/wk-20261010T035509Z/terminal-compile-reuse/`. Terminal keys include the input IR and reached pass/binary/settings prefix, retaining actual outputs and logs; early failures survive only later-pass changes. Ninety host tests cover invalidation and payload faults. Different busy-host measurement times limit speedup attribution, and changed-rule end-to-end and stock deltas remain pending.

A larger ready-subset control restored 8,604 frozen `035509` loads with six workers in 257.022 seconds (4.28 minutes), with zero compiler/KVM calls and every complete ELF matching its selected hash. The separate byte audit took 22.151 seconds. It reused 8,604 drivers, 7,902 direct codegen results and 702 source links/lowering chains. Source-graph groups (2,783 closed leaves, 447 closed roots with callees, 5,374 open graphs) do not identify the link route by themselves: the existing path inspects actual undefined ELF symbols before reusing a closed leaf without linking. Raw is `results/wk-20261010T035509Z/ready-preparation-reuse/`, cited in [analysis and adjacent CSV](../history/wk-runs/wk-20261010T035509Z-ready-preparation-reuse.md). This measures a selected unchanged host preparation phase, not a whole-image changed-rule time or admission delta; the sequential single-plugin replay remains pending.

The 2026-10-10 [99d46c39](https://github.com/eunomia-bpf/ebpfos/commit/99d46c39)
[stock-verdict reuse control](../history/wk-runs/wk-20261010T035509Z-verdict-reuse.md)
selects 10,849 complete exact-key objects from 13,592 prepared objects;
2,743 cache misses are excluded. The ordinary verification workflow takes
23.890918 seconds and reuses all 10,849 records, with the forbidden guest
callback never reached. Its selection/key phase (95.473515 seconds),
post-timing payload audit (12.869319 seconds) and attribution reparse
(46.271139 seconds) are separate. Raw is
`results/wk-20261010T035509Z/verdict-reuse/`; [0dfee9b5](https://github.com/eunomia-bpf/ebpfos/commit/0dfee9b5)
audits the adjacent 712,511-byte CSV's counts. This is a selected unchanged
host phase with zero new stock loads, not a full-image or changed-rule time.
Its own-body admissions remain reused evidence, with [named-root attribution](global-verification-attribution.md)
separate from whole-load return codes and dependency stops. No new admission
or closure gain follows. Actual ELF/callee bodies, image/BTF and loader/log
protocol supply the cache identity; incomplete gzip and later objects are
outside the frozen selection.

A later [validated packed-output restore control and CSV](../history/wk-runs/wk-20261010T110731Z-packed-cache-restore.md) avoids gzip recompression after unchanged blobs pass the existing checksum/content check. Four alternating six-worker host arms restore 320 compilation results and 384 prepared objects, with overlap between cohorts. All 4,264 files per arm match actual parent bodies/typed units and original logs; combined clocks are 2.743–2.910 seconds for recompression and 2.282–2.539 seconds for packed reuse. Reusing level-1 gzip adds 4,582,956 stored bytes per arm versus level-6 recompression. This is a selected host restore cost/storage trade-off with zero compiler/KVM calls, not a new admission or completed incremental time. Missing/damaged blobs still use the ordinary fallback; 107 host controls pass. Raw: `results/wk-20261010T110731Z/packed-cache-restore/`. The active watcher stays frozen and next-snapshot end-to-end timing remains pending.

The October 11 [inventory-reader restore and CSV](../history/wk-runs/wk-inventory-cache-20261011T021526Z.md) adds exact-input reuse for the original/prepared whole-image inventory phases, which previously always invoked the C++ reader. Four real original-inventory warm arms restore all 20,965 rows and original gzip logs exactly in 0.009906–0.011075s, with input/hash import timed separately at 0.337534s and no new reader/compiler/KVM calls. Output-directory and identical reader-path changes preserve the content recipe; changed IR/reader and damaged-table fallback have host regression coverage. The first fixture failed because a damaged restore had created the output directory before fallback; the actual C++ reader tolerates that directory and the corrected fixture now does too. A subsequent four-arm prepared-table control restores all 21,360 rows and 31,848,928 bytes exactly in 0.115918–0.140685s, after separate 0.390920s import/hash setup, again with no reader/compiler/KVM calls. Compressed failure, both executed controls and the 137-test log remain under `results/wk-inventory-cache-20261011T021526Z/`. These are warm table restores, not a cold speedup or completed single-rule timing; the active watcher stays on its recorded in-memory implementation until its completed-baseline boundary.

The October 11 [source/debug-name cache control and CSV](../history/wk-runs/wk-source-names-cache-20261011T022928Z.md) find one remaining unconditional whole-image reader after inventory reuse. The existing command cache restores its actual 20,965-row table and original gzip log in four 3–6ms warm arms under source IR, driver binary and existing context hashes. Alternate identical driver locations reuse the same record. Import/hash setup is measured separately; no duplicate reader/compiler/KVM call runs. Names remain exactly the saved attribution table, rather than a reconstructed or normalized substitute. This host observation supplies neither a cold-reader speedup ratio nor the still-pending full single-plugin clock; design P9 owns the reuse rule.

The October 11 [deferred-stage control and CSV](../history/wk-runs/wk-deferred-stages-20261011T030025Z.md) follow the remaining intermediate bitcode writes through warm stage-cache chains. All 192 selected real inputs retain their exact terminal stage, diagnostics and original logs; 160 compiled bodies also match the parent's objects and typed units. Four alternating six-worker arms reduce writes 1,453→320 and bytes 537,790,732→111,441,060, with observed lower-stage clocks 4.945–5.161s before and 3.805–4.118s after. Validated cached bytes stay in memory until a compiler miss requires them, while final typed units/objects preserve bytes and modes. Changed late plugins, corrupt-output fallback, refusal cleanup and actual file changes have host coverage; 145 tests pass. No compiler/KVM call runs in the measured control. These are selected warm host costs; the full single-plugin comparison and minutes target remain pending. Design P9 retains the exact keys and actual-verifier rule.

The October 11 [bounded decoded-blob control and CSV](../history/wk-runs/wk-blob-decode-20261011T030958Z.md) find 301 repeated successful-output references among 1,485 stage records from the earlier 192-unit workload. A bounded 32-MiB LRU reuses already validated raw/compressed bytes while actual cache-file metadata remains unchanged, and reads/checks changed files again. Four fresh-memory, six-worker arms reduce actual decompressions 1,453→1,152 and decoded bytes 537,790,732→429,115,264, with observed clocks 4.092–4.412s before and 3.796–3.919s after. Exact terminal stages, diagnostics, logs and the 160 compiled objects/typed units match. Actual changed compression, corruption after reuse with retained evidence/repair, missing files, eviction and oversized outputs have coverage; 150 host tests pass. These selected warm host costs involve no compiler/KVM call and supply no full incremental clock or new admission. The existing design P9 cache rule remains the rule location.

The [October 11 leaf-symbol control/CSV](../history/wk-runs/wk-leaf-symbol-cache-20261011.md)
retains actual ELF inspection before warm terminal preparation: 128 queries
match every stdout/routing decision, reducing 0.49–0.52s to 0.16–0.17s and
skipping 128 object writes/tool launches per warm arm. Three source-closed
leaves still have undefined data globals, so graph closure cannot substitute
for that query. Eight complete prepared ELFs also match the parent, including
`vdso_fault`'s linked data route. Keys include the existing LLVM context;
preliminary context-free controls, missing fixture state/context failures
and corrected readbacks are retained. All 173 host tests pass. This is no
KVM verdict or full incremental-clock claim. Raw:
`results/wk-leaf-symbol-cache-20261011/`.

The October 11 [deterministic preparation-stop control/CSV](../history/wk-runs/wk-preparation-failure-cache-20261011.md)
extends terminal reuse to actual failed preparations. Per-stage log hits alone
still reconstructed intermediate IR. Thirty-two frozen failures restore 296
byte-identical logs in 0.043744s, without objects, body evidence or compiler/KVM
calls; this selected host clock is not full changed-rule latency. Reached-prefix
keys keep body/prototype/member/context and tool changes meaningful, while
kills/timeouts remain transient. The running watcher had already imported
the earlier helper: reloading run alone would retain its old API and cache
exception class, so preparation refreshes the stateless helpers at its next
phase boundaries. A damaged-object fixture with a refreshed InvalidBlob
class reproduces an uncaught old-helper exception before repair; compilation
now refreshes its helper before restoration too. The fixture then falls back
to its real extracted input, with no live-cache change or real compiler/KVM.
All 187 host tests pass in 3.160s. Raw:
`results/wk-20261011T081925Z/preparation-failure-control/`; parent rows stay unchanged.

## Root cause

The October 11 [terminal-input materialization control and CSV](../history/wk-runs/wk-terminal-inputs-20261011T011400Z.md)
recover 320 real terminals in four alternating six-worker host arms. Validated
extracted bytes now stay in memory until a terminal miss: exact hits avoid 320
IR writes/unlinks and 320 working-directory creates/removes per arm. Rows,
original gzip diagnostics, BPF bodies and typed units match in all arms and
against the active parent. Clocks are 2.503/2.455s before versus 2.202/2.370s
after, with no compiler/extractor/KVM launch in the corrected controls; this
is no full incremental-time claim. The initial control passes `limit=None`
instead of the saved producer's `0`, misses the actual extraction recipe and
starts redundant readers through direct `Popen`, outside its invoke guard.
WK stops its diagnostic tree, preserves six observed live reader commands
and 23 partial rows, then checks the exact key and prohibits process launch
for the corrected measured phase. Defaults are part of a recipe, even where
both values appear to mean unlimited. Production limits/keys stay unchanged;
the rule location remains design P9 and AGENTS.md's one-batch/evidence workflow.

The October 11 [optimizer-boundary control and CSV](../history/wk-runs/wk-opt-split-20261011T005709Z.md)
separate the existing pre-O2/O2, assembly memory lowering and later refinement
commands while retaining all three actual O2 callback plugins. All 49 selected
Linux functions produce identical complete BPF objects across recipes and
match the frozen active parent. Callback counts also match. Three opt startups
increase cold aggregate worker time from 2.330s to 5.961s; this is no completed
changed-rule speedup. Intermediate bitcode differs for 48 functions: four
literal LLVM disassembly comparisons expose local SSA suffix changes after
serialization, including `tk_xtime_add`'s `subtraction.stable23` versus
`subtraction.stable1`. The first literal-equality assertion stops there; the
corrected LLVM comparison discarding only local value names matches all 49.
Original bytes and named diffs remain in compressed raw evidence. Exact input
hashes are retained for production keys; a diagnostic name-normalized comparison
cannot alias those outputs or establish general equivalence. No KVM call or
admission follows from this bounded compiler control. The candidate boundary
preserves snapshot recipes and invalidates O2 when any actual callback plugin
changes, while late refinements can retain earlier outputs. Design P9 remains
the rule location; full-rerun timing stays pending.

The October 11 [optimizer callback trace and CSV](../history/wk-runs/wk-clock-retention-20261011T003940Z.md)
also constrain a proposed narrower optimize cache. Actual LLVM 18
`default<O2>` traces with the active frozen `returns.so`, `memory.so` and
`cttz.so` contain `SourceReturns`, `MemoryLoops` and `LowerCttz`, absent when
those plugins are unloaded. Their registered pipeline-start/optimizer-last
callbacks execute transformations beyond explicitly named pass strings.
Dropping these dependencies while splitting the pipeline would omit real
compiler work. The diagnostic deploys no split or narrower cache key and
establishes no Linux equivalence or changed-rule speedup. All command traces,
generated tiny IR and actual plugin hashes are compressed beside its analysis.

The [newly ready source-group checkpoint and CSV](../history/wk-runs/wk-20261010T132432Z-early-ready-source-groups.md)
also records actual code generation varying with the linked context: `put_dec`
has 264 independent instruction bytes and 304 bytes inside `vmstat_show`.
Five of thirteen inspected body occurrences differ; retained complete body
bytes/hashes distinguish instruction changes from unchanged-sized data-address
differences. This host observation has no compiler/KVM call or new verdict.
The separate three-load stock control admits `bpf_image_ksym_init`, rejects
`folio_copy`'s nullable access and leaves its real global `copy_page` unmeasured
after a prototype stop. All four body occurrences in those measured objects
match the independently compiled parent bytes. Raw:
`results/wk-20261010T132432Z/early-ready-source-groups/`.
Function names or independent-object hashes alone would not describe the actual
loaded versions; the existing complete ELF/callee/prototype verdict key keeps
these observations separate. This does not identify a compiler bug or establish
equivalence between generated contexts. Design P9 remains the rule location.

[Cached-log recompression](cached-log-recompression.md) separately records
the archive-writing and queued-byte cost of materializing unchanged verdict
logs, including the slower whole-input diagnostic reader and unchanged
production-reader/member checks. It changes no evidence-cache key or verdict.

The 2026-10-10 [8259d5bd](https://github.com/eunomia-bpf/ebpfos/commit/8259d5bd58859c9d032c8a63d67ee021fa730d99) [completed one-plugin comparison](../history/wk-runs/wk-20261010T065157Z-comparison.md) finally supplies a full changed-artifact timing: 2,442.687 seconds including first reporting/audit/publication/cleanup, rather than any earlier unchanged-subset clock. Only `loop-counts.so` changes; its two passes prevent isolated-heuristic attribution. The 13,397 reused/631 new stock loads include 203 unchanged-object `ENOSPC` exclusions, detailed in [new loads versus changed objects](new-stock-loads-versus-changed-objects.md). All test entries remain unexecuted; +6 own-body admissions yield no closure-complete gain, and the replay's diagnostic variant does not replace the canonical current-plugin headline. Raw: `results/wk-20261010T065157Z/`, including the miss audit and actual phase clocks. Historical statements that the replay was queued describe their earlier controls, not current completion.

The complete 2026-10-10 [b505452c](https://github.com/eunomia-bpf/ebpfos/commit/b505452c)
and [9bf86823](https://github.com/eunomia-bpf/ebpfos/commit/9bf86823)
[WK publication](../history/wk-runs/wk-20261010T035509Z.md) combines 11,161
exact reused stock loads with 2,867 new KVM loads. The [named-delta audit](../history/wk-runs/wk-20261010T035509Z-delta.md)
matches all 14,028 recorded loads in 24 compressed archives, real named
successes and the closure fixed point. Its 10,240.022932-second pre-report
clock excludes reporting/audit/publication/cleanup and spans multiple changed
compiler artifacts. It is neither the earlier 23.890918-second unchanged
subset restore nor the still-queued single-plugin end-to-end replay. Cached
results remain valid for their exact inputs; later subtraction/SHA repairs
are not tested merely because these frozen rows reuse old outcomes.
[U's saved-row comparison](../archive/experiments/u-imports/wk-035509-effects-20261010.md)
retains that applicability boundary. Compilation/admission counts grant no
entry execution or runtime code-cache permission. Raw:
`results/wk-20261010T035509Z/`; analysis/CSV precede payload retention cleanup.

The separate [recursive source-walk lesson](repeated-recursive-source-closure-walks.md) owns the 2026-10-10 `7f9546e6` preparation cost left after cache hits. Its exact per-root equality control and scoped timing reduce graph work without changing compilation/verdict keys or granting new admission credit. Graph reuse and evidence-cache validity protect different results.

The separate missed build trigger is recorded in [compiler watcher input omission](compiler-watcher-input-omission.md); a correctly keyed cache alone cannot observe a source the watcher omits.

Inference: recipe labels or previous idiom matches would miss changed applicability or real dependency bodies. This is a reuse design risk addressed by the recorded cache, not a claim that every wrong-key scenario occurred.

The October 11 [successful-prefix control and CSV](../history/wk-runs/wk-lowering-prefix-20261011T0601.md) follow the 34.37-minute one-plugin replay's remaining upstream restoration cost. For 192 real original functions, an exact memory-lowering checkpoint skips four unchanged stage restores while every object, typed unit, failure and original gzip log matches the saved replay. Four fair alternating arms measure 4.859–5.769s versus 2.924–3.573s, with 1,175→607 blob decodes; changed-plugin work is already cached and excluded. The preliminary control's assumption that the replay had a compiler-only checkpoint fails before timing; it uses the complete per-function table instead. A second timing correction excludes checkpoint-writing overhead from the old path; both original controls remain compressed. Capture precedes deferred-output cleanup, and input/reached-pass/context invalidation and actual `compile_all` fallback have 165-test coverage. This is an offline host reuse result, not a new admission or completed incremental-time claim. The existing P9 rule remains unchanged.

## Options and trade-offs

No cache is simple but repeats parsing, codegen and guests at high resource cost. Label-based reuse is cheap and can misattribute stale results. Actual-input reuse with retained raw evidence costs hashing/storage and invalidation work, fits P9, and does not change stock verification. This is an offline experiment cache; a private runtime code cache remains prohibited. Benchmark speedups need actual operations/times, not cache-hit counts alone.

## Decision and rule location

[Design Measurement](../../docs/design.md) reuses unchanged content; [AGENTS.md](../../AGENTS.md) excludes a project-specific runtime code cache and redundant provenance gates.

The 2026-10-10 [6e34a786](https://github.com/eunomia-bpf/ebpfos/commit/6e34a786) terminal-outcome implementation lives in [compile_results.py](../../tools/eval/whole_image/compile_results.py). It records only a completed function outcome and the pass prefix actually reached. The cited control's 119.678-second seeding and 38.623-second independent payload audit are outside the 168.256-second restore timer; the earlier 579.305-second measurement is a different host-time cohort. Neither timer measures changed-rule compilation or stock loading. [5e68f0d9](https://github.com/eunomia-bpf/ebpfos/commit/5e68f0d9) records cleanup after analysis/CSV publication, with the frozen baseline, raw control/audit/rows and real cache retained; deleting restored temporary objects grants no new evidence or cache permission.

## Notice it early

The October 10 [running-batch preparation import](../history/wk-runs/wk-20261010T073245Z-terminal-preparation-import.md)
captures a cache-migration boundary: a watcher already inside load preparation
does not adopt a newly added terminal-result layer until its next reload.
Before its eventual payload retirement, 8,404 completed frozen preparations
(7,717 direct units and 687 image links) are imported under their actual old
binary/input keys in 33.376996s. An independent 16.066750s readback matches
all objects and 20,930 original successful stage logs. Raw scripts and tables
are under `results/wk-20261010T073245Z/terminal-preparation-import/`, with a
483,505-byte CSV beside the analysis. No object is assigned a newer compiler's
key, no worker or full-run row is changed, and no compiler/KVM call runs.
This saves only the completed snapshot; it supplies neither whole-image
coverage nor a post-fix changed-rule rerun time or new admission.

Once all preparation attempts joined, the [complete ready-object import and CSV](../history/wk-runs/wk-20261010T073245Z-terminal-preparation-import-final.md)
captured all 14,037 successful preparations in 52.235946s. Its independent
35.797642s readback matches every object and 35,034 original successful stage
logs. The 806,843-byte CSV retains all root/route/size/log totals; compressed
raw is `results/wk-20261010T073245Z/terminal-preparation-import-final/`.
The import creates no restored object/unit or new compiler/KVM call and
leaves the parent workers and rows unchanged. All 74 preparation failures
remain outside successful terminal reuse. The parent has moved to stock
verification (9,912 reused / 4,125 new loads pending); its full named-body and
closure audit and the queued post-cache rerun clock are still separate.

The October 10 [terminal preparation comparison](../history/wk-runs/wk-20261010T073245Z-terminal-preparation.md)
removes intermediate bitcode restoration after a complete load object is
already cached. For the same 384 unchanged objects (128 image links, 128
closed direct units and 128 open direct units), stage reuse takes 19.331686s
and terminal reuse takes 2.589620s with six workers. Selection/import takes
3.612958s separately. All complete BPF ELFs and dependency rows match;
an independent saved-output audit also matches all 1,536 original stage logs.
The adjacent CSV and compressed raw under
`results/wk-20261010T073245Z/terminal-preparation-reuse/` retain each selected
object, operation and clock. All 104 host tests pass, covering relevant source,
callee, prototype, storage, binary, BTF, pass and route invalidation plus
damaged/missing outputs. Graph reporting and closed-leaf symbol inspection
remain live; this caches host preparation, never admission or runtime code.
No compiler stage or KVM call runs in the control. The full watcher retains
its earlier orchestration until its next reload, and post-fix changed-rule
full latency remains unmeasured.

The separate [eager image-reader lesson](eager-image-reading-for-selected-functions.md) owns the October 10 `6dbf45b2` cost on missed source links. Its [host comparison and CSV](../history/wk-runs/wk-20261010T073245Z-lazy-link-input.md) preserve eager/lazy output equality; new linker bytes invalidate source-link recipes, while unchanged complete output can support downstream reuse. Faster preparation is separate from stock evidence validity and supplies no admission or runtime gain.

The 2026-10-10 [f1de5a65](https://github.com/eunomia-bpf/ebpfos/commit/f1de5a65) prepared-load control, [analysis/CSV](../history/wk-runs/wk-20261010T035509Z-ready-preparation-reuse.md), restores 8,604 selected complete load objects in 257.022220 seconds with six workers and zero compiler/stock loads. Its 22.150967-second byte audit is separate. Selection hashing excludes incompletely written gzip before timing; actual loaded callees/prototypes/data match. Source graph labels (2,783 closed leaves, 447 closed roots, 5,374 open graphs) differ from actual linking routes (702 reused source links, 8,604 drivers, 7,902 direct driver codegen results). ELF externs can require a link even for a source leaf. This is unchanged preparation of a selected subset, not full-inventory admission, closure completion or changed-rule latency. Raw: `results/wk-20261010T035509Z/ready-preparation-reuse/`; the existing analysis retains timing exclusions and publication-before-cleanup.

Change a pass, callee, image or log protocol independently and confirm only valid unchanged evidence is reused. Missing/killed outputs stay missing until measured.

The [final preparation import](../history/wk-runs/wk-20261010T073245Z-terminal-preparation-import-final.md),
committed in [37ce4a51](https://github.com/eunomia-bpf/ebpfos/commit/37ce4a51)
on 2026-10-10, also shows why a valid prefix cache is not complete coverage.
Compare its ready-object count with the completed preparation phase before
retiring that phase's payload. Here all 14,037 ready objects were imported;
the 74 failures remain distinct. Reloading the running watcher could adopt
new code sooner but would change the in-flight recipe; importing finished
outputs under their actual old keys preserves that baseline at extra host
work. Neither option establishes a new stock verdict or a changed-rule clock.

The [October 11 completed preparation checkpoint/CSV](../history/wk-runs/wk-20261011T145603Z-preparation-checkpoint.md) measures a full-run recurrence of the context distinction: 16,826 complete ELF hashes match across shared ready names and the loader hash is unchanged, but image/full BTF/field-authority protocol change, so all 17,817 verdict lookups miss. Original readiness gains 446 names (377 new emissions plus 69 already compiled bodies), while 248 compiled originals still stop in preparation; none of these counts is an admission. The 144.47-minute frozen clock stops before KVM and includes authority/preparation/lookups after the separate 36.48-minute compiler snapshot. Reading flat cache-operation counters as a nested map initially returned no stock-load counts; retained initial/final observer records expose the mistake and the corrected 17,817-executed/zero-reused lookup result. No compiler or guest call runs in the observer; actual production KVM commands and logs remain under `results/wk-20261011T145603Z/`. Full latency and closure await the complete named-body audit, and unchanged objects still require fresh verdicts when their consumed verifier context changes.

## Related lessons

[Terminal restores recompressing unchanged outputs](cached-log-recompression.md#terminal-cache-recompressed-unchanged-outputs) owns the 2026-10-10 packed-reuse cost/storage trade-off. Its selected host clocks and exact payload readback establish neither a new stock verdict nor a full changed-plugin latency.

[Equivalent unbounded options](unbounded-option-cache-recipe.md) records the separate diagnostic recipe mismatch in [874ed400](https://github.com/eunomia-bpf/ebpfos/commit/874ed400); its 579.305-second unchanged host restore establishes no changed-rule end-to-end or stock metric.

[python main module state](python-main-module-state.md), [report timing page budget](report-timing-page-budget.md), [guest output attribution](interleaved-serial-records.md), [stale output files](stale-output-files.md), [duplicate image batches](../../docs/dev/lessons/duplicate-image-batches.md).

The October 11 [preparation scratch control and CSV](../history/wk-runs/wk-prep-folders-20261011T013000Z.md) restore 320 exact prepared objects in four alternating arms, including open roots and closed groups with real callees. Deferring per-root scratch until a terminal miss avoids 320 directory creates/removes in each new arm, while complete object bytes, rows and original logs match the parent and other arms. Closed leaves retain their existing undefined-symbol inspection. A damaged terminal object falls back to the real typed source; cache keys are unchanged. The initial selected control omitted pending verification fields from compact compiler-checkpoint rows and failed after restore; its raw failure is retained. Corrected host subset clocks are neither KVM admission evidence nor the still-pending whole-image changed-rule time.

## Refreshed guest BTF is consumed by lowering, 2026-10-12

The [refreshed-guest partial compilation/CSV](../history/wk-runs/wk-20261011T235356Z-partial-compilation.md) retains 12,060 observed original attempts with 10,099 emissions and ten auxiliary emissions; 8,905 originals remain unobserved. Canonical source IR/BTF stay unchanged, but the guest descriptor BTF changes. Unlike image bytes and the loader library, that BTF is an actual type-pass input through `EBPFOS_TYPE_BTF`; existing consumed-input controls require these misses. The snapshot supplies no projected full count or named admission/closure delta. P9 remains in `docs/design.md`; no dependency or verdict key is weakened.

## Reported log capacity and raw-only verdict evidence, 2026-10-12

The [scoped receipt recovery/CSV](../history/wk-runs/wk-20261011T235356Z-hub-receipt-recovery.md) retains an actual audit failure: a full 64-MiB loader log was excluded by the old 8-MiB cache policy, and the auditor incorrectly required that optional receipt. The repaired policy reads the actual loader capacity/full/byte fields; older results retain the existing fallback. Eight original triplets re-audit without another guest, including one initially uncached record. Host cache-absence and corrupted-payload controls distinguish complete raw evidence from optional cache storage; key/payload mismatches still fail. The terminal 1,000,001/1,000,000 instruction diagnostic remains a real verifier rejection, not a budget change or missing-body success. Forty-seven host tests pass; the initial publication fixture's omitted history directory and correction remain compressed alongside the actual readback.

The [October15 warm-callee preparation repair/CSV](../history/wk-runs/wk-warm-callee-preparation-recovery-20261015.md) finds cached ELF symbol inspection correctly returning without a scratch directory, followed by a real-provider linker assuming that directory exists. Actual scheduler ID4312 stops on FileNotFoundError before verification; the pre-fix control reproduces it. Materialize scratch at the actual linking consumer, preserve real callee membership and missing-body obligations, and resume the saved same-input rows/graph rather than recompiling every root. All113 relevant controls pass; host orchestration identity remains separate from frozen compiler identities and historical cache accounting does not become renewed liveness.

The [BusyBox recurrence and input/compiler CSVs](../history/wk-runs/wk-busybox-warm-preparation-recovery-20261015.md) stops at `account_process_tick` ID4679, then resumes6,231 rows/1,336 real compiled bodies without root recompilation. All2,672 object/unit files and34 compiler artifacts are independently read back, with the same image/input identities and graph bytes. The explicit host repair source retains the older linker's interface rather than importing a later `--compiled-units` flag. Preparation completes691 candidates and real KVM checks resume; the host fix itself earns no admission credit.

The [194939 scheduler metadata recovery/CSV](../history/wk-runs/wk-sched-compiler-refresh-20261015T194939Z/baseline-recovery.md) hits the same compacted-support trap before compilation: a direct baseline-definition path is gone although its exact sibling tar member survives. Restore only that compressed JSON input for the frozen controller, prove the120-name preparation definition byte-identical to its predecessor, and restart the same run. Future scoped readers use exact prefixed/flat archive members, preserve live-file precedence and refuse missing members. Five host tests and the actual archived/live JSON comparison pass; no compiler/verifier/input-boundary change or admission credit follows from this availability repair.

The [October16 scoped host-tool context repair/CSVs](../history/wk-runs/wk-host-tool-cache-context-20261016T0400Z/analysis.md) finds host-build receipts still carrying guest image/BTF/canonical/native-boundary context. Source-path spelling was already normalized. A real Clang header control reproduces two builds for identical host output across guest labels; dropping only known unconsumed fields yields one build and a byte-identical restore. Actual headers, compiler/LLVM/libbpf/unknown inputs still invalidate; non-build/verdict context remains unchanged. Exact-context legacy outputs restore through existing blob validation before aliasing. All53 host controls pass,13 host executions return expected values, and no end-to-end827-cycle clock or KVM/admission gain is inferred.

## Object-specific authority changed with the ELF, 2026-10-16

The [100321 scheduler input delta/CSVs](../history/wk-runs/wk-sched-compiler-refresh-20261016T100321Z/joined-readback.md) retains unchanged image/BTF/loader and530 exact reused pairs, but account_system_index_time changes both ELF and object-specific authority protocol;245 other fresh ELFs retain their protocols. The initial host readback assumed all shared protocols were unchanged and stopped before publishing anything. Its reader and labelled assertion summary remain under results/wk-sched-compiler-refresh-20261016T100321Z/joined-readback/. The corrected comparison reports the actual consumed protocol in the fresh key instead of weakening the key or counting it as an unchanged-object repeat. Only that logic body gains admission; closure stays80. A stable image and global field table do not imply that every object's consumed authority declaration is stable.

The next7371-ID launch uses an explicit registry override, not the preceding7321-ID bootstrap. Its generic setup sentence still said predecessor; the [110548 setup/CSV](../history/wk-runs/wk-sched-compiler-refresh-20261016T110548Z/setup.md) now records the actual selected registry path, matching its live symlink. The reporting fix passes14 existing follow-up controls and restarts no compiler/guest. Input-context changes remain visible without adding an execution claim or weakening any cache key.

The [SC catalog image handoff/CSV and16 controls](../history/wk-runs/wk-native-catalog-replay-20261016T1120Z.md) finds a separate scheduling omission: the serial watcher considered committed compiler changes but ignored a queued changed guest image. The before control waits with a different image hash; the repaired watcher selects the same committed compiler immediately. An identical image hash at another path still waits. Actual stage/verdict content keys remain unchanged, and the active compiler stays pinned. Changed consumed image context must trigger the next scoped measurement even when producer source did not change.


## Prepared inventory IDs move with the native boundary, 2026-10-16

The [110548 scheduler input readback/controls](../history/wk-runs/wk-sched-compiler-refresh-20261016T110548Z/joined-readback.md) finds all752 shared numeric load IDs naming different functions after the native boundary changes. The initial unpublished host comparison paired those IDs directly and overstated newly prepared inputs as53. Joining by the canonical function name, then using each inventory's own ID, gives29 newly prepared/71 unchanged ELF-protocol pairs; all805 still require fresh verification because image/BTF changed. Initial/corrected readers and the labelled unpublished output remain in results/wk-sched-compiler-refresh-20261016T110548Z/joined-readback/. Product verdict keys already use actual object/image/BTF/loader/protocol content and were unaffected. The two earlier published same-boundary scheduler/BusyBox comparisons have0 name mismatches at shared IDs and remain valid. Extraction/load ordinals are local coordinates, not cross-inventory function identity.

## Per-load authority in physical readback, October16

The [121809 publisher recovery and CSV](../history/wk-runs/wk-sched-compiler-refresh-20261016T121809Z/physical-authority-recovery.md) stops after the805-triplet named-body audit because its physical-object reader calls `VerdictProtocols.for_object(obj)` without the actual load ID. Loading/cache recording already includes805 linked-authority sidecars. Passing that same object's ID reconstructs all805 exact ELF/protocol/receipt tuples; changed sidecars still refuse and another object's private names do not substitute.45 host controls pass. The stop is a reporting-consumer omission, not an invalid verdict key, permission grant or verifier rejection; retain the original failure and retry publication with0 new compiler/KVM calls.

## Registered graphs and compiler source retargets, October16

The [coherent7374-ID handoff and three-import CSV](../history/wk-runs/wk-current-native-exports-20261016T135856Z/analysis.md) preserves P's prior7371 registered prototype graphs while the actual compiler definition retargets two source imports (`do_brk_flags`, `pcpu_block_refresh_hint`) to new checked exports and adds one init import. Compiler/source tuples therefore change2 removed/3 added, not a monotonic union; all69 contracts remain identical. The initial unpublished union assertion stops before extracts. Actual source bindings, the two definition formats and runtime registered graphs have different roles; retaining IDs alone cannot justify an old compiler/import cache hit. The corrected readback plus a real4CPU/4GiB KVM registration boot add no body-admission/link credit. Both stopped/corrected readers, exact definition metadata and boot output remain under the cited raw run.


## Terminal reuse does not imply every source stage reused,October16

The [201949 preparation readback/CSVs](../history/wk-runs/wk-sched-compiler-refresh-20261016T201949Z/preparation-cache-readback.md) finds827 terminal receipts and806 verdicts reused,but1 whole-image preparation and2 source extractions executed. Their recorded whole-input hashes andoutputdirectories differ from151203;tools/context/environment match. All828 extracted output hashes match. This explains a valid source-stage miss followed by terminal hits,not a license to drop the changed input key. Artifact completion markers put the checkpoint at43.92min/result50.24min;these include restoration,inspection andshared-host costs and are not isolated pass profiles. Preserve actual global/callee dependencies when making preparation faster.
