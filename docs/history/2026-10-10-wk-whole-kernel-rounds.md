# wk-whole-kernel — retained report and round record

Archived on 2026-10-10. These are historical snapshots; current work follows [the implementation plan](../implementation.md). No technical sections were removed. Paths in commands retain their original repository working-directory meaning; Markdown links are rebased.

<a id="readme"></a>

## Original report: `experiments/wk-whole-kernel/README.md`

<a id="readme-whole-image-compiler-batch"></a>
# Whole-image compiler batch

Run from the repository:

```sh
python3 experiments/wk-whole-kernel/run.py --watch
```

The default uses every CPU: `--jobs N` sets the number of C++ readers,
compiler workers and concurrent KVM guests. Readers extract referenced IR in
bounded ranges, releasing LLVM contexts between ranges. Each guest has four
virtual CPUs and 4 GiB RAM. `--limit N` is a diagnostic prefix that never
publishes a whole-image headline. `--batch-size N` changes only guest packing.
Load preparation also defaults to `--jobs`; `--load-jobs N` sets its worker
count separately. Resuming with an
unchanged measurement driver reuses completed compressed load objects and
recorded preparation failures. A changed driver rebuilds those objects.
Killed or timed-out preparation processes retry once after the parallel workers
join, with the same compiler and timeout. Original gzip logs remain under
`preparation-retries/`; compiler diagnostic failures are not retried.
Resumes keep the original lowering pass list, recovered from saved compiler
commands for older runs. Preparations made with later pass wiring are archived
and retried with the original binaries and recipe; new rules enter the next
full compilation.

Inputs stay at `/workspaces/canonical/20261006-2d3e88d9f/`; the runner does not
use the changed persistent `vmlinux`. It records the actual LLVM version,
compiler binaries and saved IR/BTF/image. Canonical inputs are never copied.
Derived IR is temporary under `.build/wk-whole-kernel/`; source units,
objects, compiler output, load diagnostics and guest output are compressed
under `results/wk-<UTC>/`. Successful runs remove their temporary build.
The file-assembly pass streams P's archived original ELF into memory; the
canonical IR/BTF/images are never copied. Its compact catalog and report are
compressed with the run. The changed persistent ELF is not consumed.

Each original IR body receives independent code generation with external
linkage and the existing section, assembly, memory, loop, pointer and BTF
passes. Compiler-generated helpers are separate dependencies, excluded from
the 20,965 denominator. The original M2 census supplies idiom candidates;
they are observations, not claims that a failure has that cause.

The stock load interface requires real callee bodies. Closed leaves use their
compiled unit directly; closed compiled graphs use the existing component
linker and actual source bodies. Compiler-kept static helpers remain in caller
context. Missing bodies and open call bindings prevent a complete load; no
placeholder or native implementation is installed. Each row names the
uncompiled closure members and the actual unresolved load symbols separately:
a compiled symbol omitted by the standalone path is not relabeled as a
compiler failure. Named blockers are ranked by compiled functions blocked.
Missing extern bodies or storage bindings also belong to the normalized
dependency cause, with their raw load errors retained; `blocking_dependencies`
combines unavailable graph members and observed externs without counting
compiled members as compiler failures.
Externs naming compiled functions form a separate unresolved-binding cause
and ranking; their successful compilation and raw load errors remain recorded.

The C++ load-test entry calls the real global root using unknown scalars from
volatile mutable slots, with builtin-call folding disabled at that call site,
and test storage sized from its saved BTF or retained source debug signature.
The entry is never executed. The stock verifier checks the global body on its
own with BTF argument types; storage values do not specialize its arguments.
No pointer tags or privileges are invented. A successful load establishes
admission in this program context, not execution or source equivalence.
Own-body admission requires the stock verifier's named global-function
success. It remains admitted when a later global callee fails the whole load.
The C++ measurement driver places the root first in LLVM function order, ahead
of real callee bodies; each callee retains its real body and prototype.
The report attributes every `Validating`/success section by function name,
records rejected bodies and bodies not reached before stock's first failure,
and joins independently checked globals across this batch's actual loads.
`rc` and `load_verification` continue to report the whole load separately.
Aggregate global counts and static caller-context checks never establish global
admission. The canonical KVM control admits a scalar caller's own global body,
rejects its actual global callee's scalar-to-pointer load, and withholds
closure-complete (`results/wk-subprogram-controls-20261008/`).

The loader requests stock log level 2, which retains each named global check;
level 1 resets earlier successful checks and can leave only the last success.
The measurement driver clears native function/data placement labels in IR,
allowing libbpf to link ordinary `.text`/`.data`/`.rodata`/`.bss` sections while
preserving bodies, initializers and prototypes. Genuine BPF map/license sections
remain. Canonical KVM controls cover real callees and mutable state originally
in `.init.text`, `.meminit.text` and `.init.data`
(`results/wk-section-controls-20261008/`). The full-run delta states when its
measurement protocol changes; completed older logs cannot recover discarded
success messages.

`per-function.jsonl.gz` records codegen success/failure and stage, global
function instruction count, load result, the first terminating verifier
diagnostic and instruction, error class, candidate idioms and closure-complete.
Instruction count is null if codegen failed. `load_instructions` includes the
test entry and linked helpers. Closure-complete is a fixed point over current own-body
admissions with every external or unresolved indirect edge blocking it;
historical fixture admissions are not mixed in.
`auxiliary-functions.jsonl.gz` supplies measured assembly and compiler-generated
dependencies for that fixed point; these rows never enlarge the denominator.

The measurement driver discards unused image declarations and debug inventories
before subsequent passes. A canonical leaf load unit shrank from 53 MB to
165 KB; reachable signature and object types remain. Canonical KVM controls
still admit the guarded object access and pure void export, and reject the
out-of-bounds access and unresolved callee (`results/wk-compact-dce-controls-20261007/`).
The direct-leaf path passes the same controls through the complete batch
compiler pipeline (`results/wk-standalone-controls-20261007/`).
`--resume results/wk-<UTC>` recovers an interrupted load-preparation phase using
that run's completed compilation outputs and plugins, rebuilding only the
measurement driver. It preserves the interrupted outputs compressed. Subsequent
watcher iterations produce a complete image table using current compiler sources
and content-addressed reuse.
Mutable source state stays externally observable across units: an O2 regression
checks that a shared read and write survive extraction. The first baseline used
private state and is marked with that limitation; its delta includes this batch
repair as well as owner compiler changes.

The guest leaves shutdown to the host after sending `WK_COMPLETE`. Canonical
poweroff could interleave printk into the archive or halt before queued serial
bytes drained. `--resume-verification results/wk-<UTC>` preserves interrupted
streams, recovers complete records and repeats only loads missing records.
Three bitmap loaders were killed before writing their result in the canonical
whole-image run. Complete records in those guest archives remain usable;
missing records are retried in individual guests with the same
image, real compiled bodies and stock verifier limits. Original partial
archives and loader output remain compressed. A missing result never becomes
a verifier rejection or an admission. Verification recovery also applies
completed-run cleanup and retention.
The five KVM controls also pass with this transport and state repair
(`results/wk-transport-state-controls-20261008/`).

`--watch` commits and pushes each completed one-page report with its explicit
pathspec, then reruns if compiler sources or
batch orchestration changed. Reports include the admission delta from the
preceding full run. Compiler pass wiring is in `PLUGINS` and `stages()` in
`run.py`; owner lanes can add their established generic pass there. New idiom
fixes and their differential evidence belong to those lanes.
Preparation failures keep their compressed diagnostics and leave the watcher
alive; a compiler change reloads the runner and invalidates affected cache keys.

`results/wk-cache/` is an offline experiment cache, not a runtime code cache.
Each per-function stage keys its input IR bytes, pass recipe, exact plugin
binaries, LLVM and canonical descriptor inputs. A changed pass re-evaluates
every candidate unit; unchanged output bytes reuse downstream passes. Cached
extraction avoids repeated whole-image parsing when the prepared image and
reader are unchanged. Builds key their transitive source/header contents.
Closure linking and driver preparation cache their actual input modules,
members and binaries. Previously matched idiom lists never skip a changed rule:
that would miss newly applicable functions.

Stock verdict keys hash the entire loaded ELF (real callee bodies, BTF
prototypes and data included), kernel image/BTF, loader and measurement
protocol. Cached complete raw triplets are preserved in `kvm/cached.tar.gz`
with their origins in per-function rows. The independent stock-log and closure
audit checks them alongside fresh KVM records and checks each reuse key
against the actual load object. Killed/timed-out compiler processes and
transient allocation failures are not reused. Canonical-input changes
invalidate all keys. Cold cache/bootstrap runs still perform missing work;
later runs execute invalidated stages and load changed objects.

`cache-metrics.json.gz` records operations and elapsed time. Immutable,
compressed blobs deduplicate identical outputs. Raw objects and intermediate
units are still removed after publication. Cache collection keeps entries
reachable from the latest two completed cache manifests and active runs; it
never collects during an active compiler/measurement.
`benchmark_cache.py --build BUILD --out RESULTS` exercises actual canonical
KVM admission and a caller admitted before a real global callee rejection,
then reuses unchanged compile/load outputs. Its timing is a bounded control,
not a whole-image single-rule timing; the latter belongs in STATUS.
A queued `.build/wk-whole-kernel/single-pass-benchmark.json` names a plugin and
replacement binary. After cache bootstrap, the same watcher sequentially
replays the complete image with the preceding compiler snapshot and only that
plugin replaced. It audits every row, records total elapsed time in
`single-pass-timing.json.gz`, and publishes the timing beside the current
report. Benchmark tables retain their actual frozen compiler identities and
are excluded from subsequent production delta baselines. This does not start
a competing full batch or copy canonical assets.
The observed pre-Linux guest boot stall has a two-minute startup watchdog;
raw serial output is preserved and only missing loads are retried. A guest
transport failure never becomes a function rejection or a cached verdict.

Batch regression checks:

```sh
python3 experiments/wk-whole-kernel/test_batch.py --units PATH_TO_BUILT_UNITS
```

They cover loss of alias edges, extraction of the wrong body, retained source
data and parameter debug types, first-error attribution and closure cycles
with rejected, missing and indirect dependencies. They are host diagnostics.
`--guest-build BUILD --out RESULTS` also checks real canonical-KVM global
admission, bounds and unresolved-symbol rejections, and that O2 retains the
measurement call to a pure void export. These are load checks, not execution.

The top twenty clusters rank normalized causes alone. Compiler diagnostics and
M2 candidate sets are breakdowns within a cause, retained in `summary.json.gz`.
Encoded and legacy body names in prototype and return diagnostics do not split
a cause; the complete original messages remain in the diagnostic breakdown.
Inline assembly belongs to P (effect semantics with U), unimplemented LLVM
opcodes to U, CALLX/8d to SC, and linkage/BTF sizes/pointer provenance to V.
`subprogram-verdicts.jsonl.gz` retains the observed checks with load IDs.
After publishing a full per-function table, disposable load objects, compiled
objects and intermediate units are deleted. Only the latest two completed full
raw runs remain, whether directories or externally compressed archives.
Compact tables, graph and summary are preserved for every completed run in
`results/wk-history/<run>.tar.gz`, including the latest runs, so external raw
compression cannot erase the next report's delta baseline. Active runs and
diagnostic controls are excluded from retention.
Reports also stream these compact archives from `results/wk-history.tar.gz`
when shared disk cleanup compresses the history directory; no raw logs or
canonical inputs are unpacked for comparisons.
The `compile` directory becomes a `.zip` bundle as soon as compilation ends;
`rows` and `link` are bundled after the full run. Bundles retain unchanged gzip
members to avoid filesystem block overhead during load preparation. For example,
`unzip -p results/RUN/compile.zip ID/codegen.gz | gzip -dc` reads a raw diagnostic.
Reports read either form. Bundles pass CRC validation before directories are
removed; retention operations are serialized across full runs.

Admission deltas compare full runs with the same canonical IR, descriptor BTF
and guest image. An explicit alternate `--kernel-build` starts a separate
baseline; its first report has no compiler delta against the canonical guest.
Every run saves its report as `results/RUN/STATUS.md.gz`. Alternate-image runs
leave the canonical `STATUS.md` unchanged unless `--publish` or `--watch`
requests publication after the saved-result audit.
Historical identities remain available after raw-log retention.

Full runs and verification recovery automatically compare the reported
own-body verdicts with named stock successes in complete saved KVM records,
including successes retained when a later callee fails. Killed-loader output
must have a completed retry. The audit also recomputes closure-complete and
checks normalized cause and blocking-callee ranks against the per-function
records before committing the report or deleting intermediate objects.
If that comparison fails, the summary remains as `unverified-summary.json.gz`
with the compressed audit failure; it is excluded from completed baselines and
cleanup, and the compiler-change watcher remains running.
`whole-run-audit.json.gz` records this comparison; `function-delta.json.gz`
names gained and lost functions for each gradient. Both stay in compact
history after older raw logs are removed. This reads existing execution
evidence and does not execute programs or establish source equivalence.
To repeat that check on a retained full run:

```sh
python3 experiments/wk-whole-kernel/audit.py results/wk-<UTC>
```


# Additional report snapshots
# wk-whole-kernel — retained report and round record

Archived on 2026-10-10. These are historical snapshots; current work follows [the implementation plan](../implementation.md). No technical sections were removed. Paths in commands retain their original repository working-directory meaning; Markdown links are rebased.

<a id="status"></a>

## Original report: `experiments/wk-whole-kernel/STATUS.md`

<a id="status-whole-image-batch"></a>
# Whole-image batch

Last completed run: compiled **13893/20,965**; own-body admitted **2829/20,965**; closure-complete **2602/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +0 (0 gained/0 lost); own-body admitted +20 (21 gained/1 lost); closure-complete +18 (18 gained/0 lost). No per-rule attribution.

Loss: `bpf_prog_ksym_find` is unmeasured: the driver reaches the stock 8,193-jump limit before its body (U); compiled body remains 15 instructions. No closure loss.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

| Normalized cause | Functions | Owner | Largest M2 candidate set (breakdown only) | Three examples |
|---|---:|---|---|---|
| dependency not compiled | 9334 | P/U/V/SC (callees) | possible write: 1776 | `HUF_decompress1X1_DCtx_wksp`, `HUF_decompress1X2_DCtx_wksp`, `HUF_decompress1X_DCtx_wksp` |
| inline assembly: typed CPU/context storage binding required | 3609 | P | field write, possible write, unknown effects…: 288 | `___d_drop`, `___migrate_enable`, `___perf_sw_event` |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC | indirect call, unknown loop bound, pointer walk: 317 | `ZSTD_DCtx_loadDictionary_advanced`, `ZSTD_DCtx_refDDict`, `ZSTD_DCtx_reset` |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 228 | P | none: 15 | `BUG_func`, `__apply_relocation`, `__bpf_map_area_alloc` |
| verifier_limit: The sequence of # jumps is too complex. | 196 | U | none: 52 | `__absent_pages_in_range`, `__acpi_release_global_lock`, `__bitmap_equal` |
| loop_bound: infinite loop detected at insn # | 187 | U | unknown loop bound: 53 | `__acpi_acquire_global_lock`, `__find_event_file`, `__genradix_iter_peek` |
| pointer_provenance: # invalid mem access 'mem_or_null' | 165 | V | field write: 35 | `FSE_initDState`, `LZ4_decompress_fast_continue`, `LZ4_decompress_safe_continue` |
| verifier stopped at memory store without diagnostic | 148 | U | field write: 32 | `ZSTD_copyDCtx`, `__bpf_list_del`, `__bpf_lru_node_move_to_free` |
| dependency binding unresolved | 139 | SC | none: 37 | `__initstub__kmod_bpf_trace__839_2230_send_signal_irq_work_init4`, `__initstub__kmod_irq__698_74_trace_init_perf_perm_irq_work_exitearly`, `__irq_msi_compose_msg` |
| inline assembly: Linux exception recovery (MOVSB, type 3) | 129 | P | user copy, user copy candidate: 19 | `__x64_sys_adjtimex`, `__x64_sys_capget`, `__x64_sys_copy_file_range` |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 110 | V | field write: 21 | `BIT_initDStream`, `BIT_initDStream.16695`, `FSE_buildDTable_internal` |
| pointer_provenance: # invalid mem access 'scalar' | 109 | V | none: 17 | `ZSTD_DDictHashSet_emplaceDDict`, `__device_links_queue_sync_state`, `__find_governor` |
| codegen: unimplemented opcode | 106 | U | possible write: 17 | `__devres_alloc_node`, `__kmalloc_cache_node_noprof`, `__kmalloc_cache_noprof` |
| inline assembly: Linux exception recovery (RDMSR, type 9) | 98 | P | possible write, rcu, user copy candidate: 30 | `__rdmsr_on_cpu`, `__show_regs`, `__switch_to_xtra` |
| codegen: unsupported argument ABI | 91 | V | possible write: 10 | `HUF_readDTableX1_wksp`, `HUF_readDTableX2_wksp`, `HUF_readStats` |
| offset_bounds: # unbounded memory access, make sure to bounds check any such access | 76 | V | none: 34 | `HUF_selectDecoder`, `__bitmap_and`, `__bitmap_andnot` |
| inline assembly: opcode=OR8mi; instruction or operand lowering required | 72 | P | field write, global write, possible write: 11 | `__fw_devlink_pickup_dangling_consumers`, `__oom_reap_task_mm`, `alps_set_abs_params_mt_common` |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 69 | V | none: 8 | `HUF_fillDTableX2ForWeight`, `LZ4_decompress_fast`, `LZ4_decompress_fast_extDict` |
| inline assembly: Linux exception recovery (WRMSR, type 8) | 67 | P | possible write, rcu, user copy candidate: 16 | `__apply_microcode`, `__apply_microcode_amd`, `__intel_pmu_enable_all` |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 65 | V | per CPU: 29 | `__futex_hash`, `acpi_get_processor_handle`, `acpi_map_cpuid` |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8941 (not compiled, P); `__ebpfos_bound_apic_call_read` 8923 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8923 (not compiled, P); `_prb_read_valid` 8920 (not compiled, P); `ktime_get_with_offset` 8918 (not compiled, SC). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 14; `rcu_sr_normal_gp_cleanup_work` 11; `ftrace_stub` 9.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261009T212020Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores). P9 cache committed (62 tests); population active `wk-20261010T001808Z`, watcher PID 1857242. Whole-image single-rule timing queued; minutes target unmeasured. Two-function KVM control: cold 1.864s, warm 0.009s.


## Active compile-only report before condensation

# Whole-image batch

Last completed run: compiled **13893/20,965**; own-body admitted **2829/20,965**; closure-complete **2602/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +0 (0 gained/0 lost); own-body admitted +20 (21 gained/1 lost); closure-complete +18 (18 gained/0 lost). No per-rule attribution.

Active `wk-20261010T001808Z`: compilation audited **13851/20,965**, delta **-42 (17 gained/59 lost)** against the last completed run. 58 losses need typed CPU/context storage binding (P); one exceeds BPF stack (U). Eight previously admitted and five previously closure-complete functions now fail compilation. Stock admission and closure verdicts remain pending. [Full compiler cause rank](../../results/wk-20261010T001808Z/compiler-clusters.json.gz). [Compile delta and names](../../results/wk-20261010T001808Z/compiler-function-delta.json.gz); [independent ELF audit](../../results/wk-20261010T001808Z/compiled-object-audit.json.gz).

Active source graph: **9,072 compiled functions reach an uncompiled callee**; 9,098 reach any missing/unavailable/indirect dependency (overlapping sets). Compilation-stage blocking rank: `sized_strscpy` 8,752 (P); `__ebpfos_bound_apic_call_read` 8,737 (unavailable, SC); `copy_from_kernel_nofault` 8,737 (P); `_prb_read_valid` 8,734 (P); `__mod_zone_page_state` 8,733 (P). This is a structural ranking, with admission/closure pending. [Full current rank and reachability checks](../../results/wk-20261010T001808Z/compilation-dependency-ranking.json.gz).

| Current compile-only normalized cause | Functions | Owner |
|---|---:|---|
| inline assembly: typed CPU/context storage binding required | 3675 | P |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 223 | P |
| inline assembly: Linux exception recovery (MOVSB, type 3) | 129 | P |
| codegen: unimplemented opcode | 106 | U |

Completed-run loss: `bpf_prog_ksym_find` is unmeasured: the driver reaches the stock 8,193-jump limit before its body (U); compiled body remains 15 instructions. No closure loss.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

| Completed-run normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9334 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3609 | P |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 228 | P |
| verifier_limit: The sequence of # jumps is too complex. | 196 | U |
| loop_bound: infinite loop detected at insn # | 187 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 165 | V |
| verifier stopped at memory store without diagnostic | 148 | U |
| codegen: unimplemented opcode | 106 | U |

Completed-run missing callees ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8941 (P); `__ebpfos_bound_apic_call_read` 8923 (unavailable body/binding, SC); `copy_from_kernel_nofault` 8923 (P); `_prb_read_valid` 8920 (P); `ktime_get_with_offset` 8918 (SC).

Open: missing bodies/bindings and open edges block closure coverage. Full diagnostics, examples and named-callee rankings: [results/wk-20261009T212020Z/summary.json.gz](../../results/wk-20261009T212020Z/summary.json.gz). All-eBPF execution and whole-image single-rule timing remain unmeasured. P9 cache: 68 tests pass; population `wk-20261010T001808Z` has completed compilation; load preparation is active. Single-pass timing follows automatically, with compilation/load preparation/stock-verdict/audit phases recorded. Rebuildable compressed cache blobs use host scratch; raw evidence stays on the shared volume. Two-function KVM control: cold 1.864s, warm 0.009s (bounded control). WK is the sole full-run owner.

[Full technical record and rounds](2026-10-10-wk-whole-kernel-rounds.md#status).


## Stock checkpoint report before condensation

# Whole-image batch

Last completed `212020`: **13,893/20,965 compiled; 2,829 own-body admitted; 2,602 closure-complete**. Delta: compiled 0; admitted +20 (21 gained/one lost); closed +18 (18 gained/zero lost). No per-rule attribution. All-eBPF boot/BusyBox untested.

Active `wk-20261010T001808Z`: **13,851 compiled**, -42 (17 gained/59 lost). 58 losses require typed CPU/context storage (U); one exceeds BPF stack (U). Eight formerly admitted/five formerly closed now fail compilation; stock admission/closure pending. [Causes](../../results/wk-20261010T001808Z/compiler-clusters.json.gz), [names/delta](../../results/wk-20261010T001808Z/compiler-function-delta.json.gz), [ELF audit](../../results/wk-20261010T001808Z/compiled-object-audit.json.gz).

Early stock checkpoint: **115/512 selected originals own-body admitted** in 248.930s; six gained/nine lost versus `212020` in this cohort (six own CPU-offset rejections; three unmeasured). 494 raw verdicts reusable; 18 saturated 8-MiB logs stay uncached. Full admission/closure delta remains pending. [Rows, cause clusters and blocker rank](../../results/wk-early-stock-20261010T0144/summary.json.gz).

Active graph: 9,072 compiled functions reach uncompiled callees; 9,098 reach missing/unavailable/indirect dependencies (overlapping). Structural blocker rank: `sized_strscpy` 8,752 (P); `__ebpfos_bound_apic_call_read` 8,737 (unavailable, SC); `copy_from_kernel_nofault` 8,737 (P); `_prb_read_valid` 8,734 (U); `__mod_zone_page_state` 8,733 (U). [Full rank/checks](../../results/wk-20261010T001808Z/compilation-dependency-ranking.json.gz).

| Current compile-only normalized cause | Functions | Owner |
|---|---:|---|
| inline assembly: typed CPU/context storage binding required | 3675 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 223 | P |
| inline assembly: Linux exception recovery (MOVSB, type 3) | 129 | P |
| codegen: unimplemented opcode | 106 | U |

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission requires that named global's success, including before a later callee rejects. Real callees stay global except compiler-kept static helpers checked in caller context. Missing bodies/bindings and interrupted checks are unmeasured; no placeholders. Entries never execute.

| Completed-run normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9334 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3609 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 228 | P |
| verifier_limit: The sequence of # jumps is too complex. | 196 | U |
| loop_bound: infinite loop detected at insn # | 187 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 165 | V |
| verifier stopped at memory store without diagnostic | 148 | U |
| codegen: unimplemented opcode | 106 | U |

Completed loss: `bpf_prog_ksym_find` unmeasured because its driver reaches 8,193 jumps before the 15-instruction body (U); no closure loss. Completed blocker rank: `sized_strscpy` 8,941 (P); `__ebpfos_bound_apic_call_read` 8,923 (unavailable, SC); `copy_from_kernel_nofault` 8,923 (P); `_prb_read_valid` 8,920 (U); `ktime_get_with_offset` 8,918 (SC); sets overlap.

**Open:** missing bodies/bindings/open edges; all-eBPF execution; single-rule whole-image timing. [Completed diagnostics](../../results/wk-20261009T212020Z/summary.json.gz). Per-CPU owner labels corrected to U; measured counts unchanged. P9 cache: 70 tests pass; active compilation complete, load preparation active. Single-pass timing follows with compilation/preparation/verdict/audit phases. Rebuildable compressed cache uses host scratch; raw stays on shared disk. Two-function KVM timing: cold 1.864s, warm 0.009s (bounded control). [12 unchanged load preparations](../../results/wk-cache-preparation-controls-20261010/result.json.gz): 1.584s; exact ELF matches, zero compiler/KVM calls (bounded). WK is the sole full-run owner.

[Full report and rounds](2026-10-10-wk-whole-kernel-rounds.md#active-compile-only-report-before-condensation). [Preservation audit](../../results/docs-cleanup-wk-active-report-20261010.tar.gz).


## Three-function stock follow-up report before condensation

# Whole-image batch

Last completed `212020`: **13,893/20,965 compiled; 2,829 own-body admitted; 2,602 closure-complete**. Delta: compiled 0; admitted +20 (21 gained/one lost); closed +18 (18 gained/zero lost). No per-rule attribution. All-eBPF boot/BusyBox untested.

Active `wk-20261010T001808Z`: **13,851 compiled**, -42 (17 gained/59 lost). 58 losses require typed CPU/context storage (U); one exceeds BPF stack (U). Eight formerly admitted/five formerly closed now fail compilation; full stock admission/closure pending. [Causes](../../results/wk-20261010T001808Z/compiler-clusters.json.gz), [names/delta](../../results/wk-20261010T001808Z/compiler-function-delta.json.gz), [ELF audit](../../results/wk-20261010T001808Z/compiled-object-audit.json.gz).

Early stock checkpoint: **115/512 selected originals own-body admitted** in 248.930s; six gained/nine lost versus `212020` in this cohort (six own CPU-offset rejections; three unmeasured). 494 raw verdicts reusable; 18 saturated 8-MiB logs stay uncached. Full admission/closure delta remains pending. [Checkpoint](../../results/wk-early-stock-20261010T0144/summary.json.gz). Three further compilation gains remain unmeasured: `arg_track_join`/`__free_by_rcu` reach uncompiled dependencies and lack compiled callee bodies in their open load groups; `clear_stack_for_all_offs` stops at a callee return-ABI error with a saturated log. Two additional raw verdicts reusable. [Rows/causes/blockers](../../results/wk-newly-compiled-stock-20261010/summary.json.gz).

Active graph: 9,072 compiled functions reach uncompiled callees; 9,098 reach missing/unavailable/indirect dependencies (overlapping). Structural blocker rank: `sized_strscpy` 8,752 (P); `__ebpfos_bound_apic_call_read` 8,737 (unavailable, SC); `copy_from_kernel_nofault` 8,737 (P); `_prb_read_valid` 8,734 (U); `__mod_zone_page_state` 8,733 (U). [Full rank/checks](../../results/wk-20261010T001808Z/compilation-dependency-ranking.json.gz).

| Current compile-only normalized cause | Functions | Owner |
|---|---:|---|
| inline assembly: typed CPU/context storage binding required | 3675 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 223 | P |
| inline assembly: Linux exception recovery (MOVSB, type 3) | 129 | P |
| codegen: unimplemented opcode | 106 | U |

Canonical LLVM 18.1.3 IR/BTF; stock `2d3e88d9f` KVM, limits unchanged. Admission requires named-global success, including before later callee rejection. Callees stay global except compiler-kept static helpers checked in caller context. Missing bodies/bindings/interrupted checks are unmeasured; no placeholders. Entries never execute.

| Completed-run normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9334 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3609 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 228 | P |
| verifier_limit: The sequence of # jumps is too complex. | 196 | U |
| loop_bound: infinite loop detected at insn # | 187 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 165 | V |
| verifier stopped at memory store without diagnostic | 148 | U |
| codegen: unimplemented opcode | 106 | U |

Completed loss: `bpf_prog_ksym_find` unmeasured; driver hits 8,193 jumps before its 15-instruction body (U); no closure loss. Completed blocker rank: `sized_strscpy` 8,941 (P); `__ebpfos_bound_apic_call_read` 8,923 (unavailable, SC); `copy_from_kernel_nofault` 8,923 (P); `_prb_read_valid` 8,920 (U); `ktime_get_with_offset` 8,918 (SC); sets overlap.

**Open:** missing bodies/bindings/open edges; all-eBPF execution; single-rule whole-image timing. [Completed diagnostics](../../results/wk-20261009T212020Z/summary.json.gz). P9 cache: 70 tests pass; compilation complete, load preparation active. Timing follows with compilation/preparation/verdict/audit phases. Compressed rebuildable cache uses host scratch; raw stays on shared disk. Two-function KVM: cold 1.864s, warm 0.009s (bounded). [12 unchanged load preparations](../../results/wk-cache-preparation-controls-20261010/result.json.gz): 1.584s; identical ELF; zero compiler/KVM calls (bounded). WK is the sole full-run owner.

[Full report and rounds](2026-10-10-wk-whole-kernel-rounds.md#stock-checkpoint-report-before-condensation). [Preservation audit](../../results/docs-cleanup-wk-checkpoint-report-20261010.tar.gz).


## Raw-row cluster recovery report before condensation

# Whole-image batch

Last completed `212020`: **13,893/20,965 compiled; 2,829 own-body admitted; 2,602 closure-complete**. Delta: compiled 0; admitted +20 (21 gained/one lost); closed +18 (18 gained/zero lost). Per-rule attribution unavailable; all-eBPF boot/BusyBox untested.

Active `wk-20261010T001808Z`: **13,851 compiled**, -42 (17 gained/59 lost). 58 losses require typed CPU/context storage (U); one exceeds BPF stack (U). Eight formerly admitted/five formerly closed now fail compilation; full stock admission/closure pending. [Causes](../../results/wk-20261010T001808Z/compiler-clusters.json.gz), [names/delta](../../results/wk-20261010T001808Z/compiler-function-delta.json.gz), [ELF audit](../../results/wk-20261010T001808Z/compiled-object-audit.json.gz).

Early stock checkpoint: **115/512 selected originals own-body admitted** in 248.930s; six gained/nine lost versus `212020` in this cohort (six own CPU-offset rejections; three unmeasured). 494 raw verdicts reusable; 18 saturated 8-MiB logs stay uncached. Full admission/closure delta remains pending. [Checkpoint](../../results/wk-early-stock-20261010T0144/summary.json.gz). Three compilation gains unmeasured: `arg_track_join`/`__free_by_rcu` lack compiled dependencies in open load groups; `clear_stack_for_all_offs` hits a callee return-ABI error, log saturated. Two more raw verdicts reusable. [Rows/causes/blockers](../../results/wk-newly-compiled-stock-20261010/summary.json.gz).

Active graph: 9,072 compiled roots reach uncompiled callees; 9,098 reach missing/unavailable/indirect dependencies (overlap). Blockers: `sized_strscpy` 8,752 (P); `__ebpfos_bound_apic_call_read` 8,737 (unavailable, SC); `copy_from_kernel_nofault` 8,737 (P); `_prb_read_valid` 8,734 (U); `__mod_zone_page_state` 8,733 (U). [Full rank/checks](../../results/wk-20261010T001808Z/compilation-dependency-ranking.json.gz).

| Current compile-only normalized cause | Functions | Owner |
|---|---:|---|
| inline assembly: typed CPU/context storage binding required | 3675 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 223 | P |
| inline assembly: Linux exception recovery (MOVSB, type 3) | 129 | P |
| codegen: unimplemented opcode | 106 | U |

Canonical LLVM 18.1.3 IR/BTF; stock `2d3e88d9f` KVM, unchanged limits. Named-global success counts before later callee rejection; static helpers use caller context. Missing bodies/bindings/interrupted checks unmeasured; no placeholders or entry execution.

| Completed-run normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9334 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3609 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 228 | P |
| verifier_limit: The sequence of # jumps is too complex. | 196 | U |
| loop_bound: infinite loop detected at insn # | 187 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 165 | V |
| verifier stopped at memory store without diagnostic | 148 | U |
| codegen: unimplemented opcode | 106 | U |

Completed loss: `bpf_prog_ksym_find` unmeasured: driver 8,193 jumps before its 15-instruction body (U); no closure loss. Blockers: `sized_strscpy` 8,941 (P); `__ebpfos_bound_apic_call_read` 8,923 (unavailable, SC); `copy_from_kernel_nofault` 8,923 (P); `_prb_read_valid` 8,920 (U); `ktime_get_with_offset` 8,918 (SC); sets overlap.

**Open:** bodies/bindings/edges, all-eBPF execution, per-rule timing. [Completed diagnostics](../../results/wk-20261009T212020Z/summary.json.gz). P9: 71 tests pass; raw-row cluster recovery matches retained evidence without new loads; compilation complete, preparation active. Timing: compilation/preparation/verdict/audit. Rebuildable cache compressed in host scratch; raw on shared disk. Two-function KVM: cold 1.864s, warm 0.009s (bounded). [12 unchanged load preparations](../../results/wk-cache-preparation-controls-20261010/result.json.gz): 1.584s, identical ELF, zero compiler/KVM calls (bounded). WK alone runs full batches.

[Full report and rounds](2026-10-10-wk-whole-kernel-rounds.md#three-function-stock-follow-up-report-before-condensation). [Preservation audit](../../results/docs-cleanup-wk-followup-stock-report-20261010.tar.gz).


## Compilation-gain stock report before condensation

# Whole-image batch

Last completed `212020`: **13,893/20,965 compiled; 2,829 own-body admitted; 2,602 closure-complete**. Delta: compiled 0; admitted +20 (21 gained/one lost); closed +18 (18 gained/zero lost). Per-rule attribution unavailable; all-eBPF boot/BusyBox untested.

Active `wk-20261010T001808Z`: **13,851 compiled**, -42 (17 gained/59 lost). 58 losses require typed CPU/context storage (U); one exceeds BPF stack (U). Eight formerly admitted/five formerly closed now fail compilation; full stock admission/closure pending. [Causes](../../results/wk-20261010T001808Z/compiler-clusters.json.gz), [names/delta](../../results/wk-20261010T001808Z/compiler-function-delta.json.gz), [ELF audit](../../results/wk-20261010T001808Z/compiled-object-audit.json.gz).

Early stock checkpoint: **115/512 selected originals own-body admitted** in 248.930s; six gained/nine lost versus `212020` in this cohort (six own CPU-offset rejections; three unmeasured). 494 raw verdicts reusable; 18 saturated 8-MiB logs stay uncached. Full admission/closure delta pending. [Checkpoint](../../results/wk-early-stock-20261010T0144/summary.json.gz).

Of 17 compilation gains, **13 load attempts: one own body admitted; 12 unmeasured**. Latest nine stop at dependencies in 9.554s; all nine raw verdicts reusable. `mod_node_page_state` blocks six and `down_write` one (U); two loads name compiled callees absent from open groups. [Coverage](../../results/wk-compile-gains-stock-20261010/compilation-gain-coverage.json.gz), [observed callees](../../results/wk-compile-gains-stock-20261010/observed-load-symbols.json.gz). [Earlier three](../../results/wk-newly-compiled-stock-20261010/summary.json.gz) remain unmeasured after open groups/callee ABI stop (one saturated log).

Active graph: 9,072 compiled roots reach uncompiled callees; 9,098 reach missing/unavailable/indirect dependencies (overlap). Blockers: `sized_strscpy` 8,752 (P); `__ebpfos_bound_apic_call_read` 8,737 (unavailable, SC); `copy_from_kernel_nofault` 8,737 (P); `_prb_read_valid` 8,734 (U); `__mod_zone_page_state` 8,733 (U). [Full rank/checks](../../results/wk-20261010T001808Z/compilation-dependency-ranking.json.gz).

| Current compile-only normalized cause | Functions | Owner |
|---|---:|---|
| inline assembly: typed CPU/context storage binding required | 3675 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 223 | P |
| inline assembly: Linux exception recovery (MOVSB, type 3) | 129 | P |
| codegen: unimplemented opcode | 106 | U |

Canonical LLVM 18.1.3 IR/BTF; stock `2d3e88d9f` KVM, unchanged limits. Named-global success counts before later callee rejection; static helpers use caller context. Missing bodies/bindings/interrupted checks unmeasured; no placeholders or entry execution.

| Completed-run normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9334 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3609 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 228 | P |
| verifier_limit: The sequence of # jumps is too complex. | 196 | U |
| loop_bound: infinite loop detected at insn # | 187 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 165 | V |
| verifier stopped at memory store without diagnostic | 148 | U |
| codegen: unimplemented opcode | 106 | U |

Completed loss: `bpf_prog_ksym_find` unmeasured: driver 8,193 jumps before its 15-instruction body (U); no closure loss. Blockers: `sized_strscpy` 8,941 (P); `__ebpfos_bound_apic_call_read` 8,923 (unavailable, SC); `copy_from_kernel_nofault` 8,923 (P); `_prb_read_valid` 8,920 (U); `ktime_get_with_offset` 8,918 (SC); sets overlap.

**Open:** bodies/bindings/edges, all-eBPF execution, per-rule timing. [Completed diagnostics](../../results/wk-20261009T212020Z/summary.json.gz). P9: 71 tests pass; raw-row clusters recovered from retained evidence, no loads; compilation complete, preparation active. Timing: compilation/preparation/verdict/audit. Compressed rebuildable cache in host scratch; raw on shared disk. Two-function KVM: cold 1.864s, warm 0.009s (bounded). [12 unchanged load preparations](../../results/wk-cache-preparation-controls-20261010/result.json.gz): 1.584s, identical ELF, zero compiler/KVM calls (bounded). WK alone runs full batches.

[Full report and rounds](2026-10-10-wk-whole-kernel-rounds.md#raw-row-cluster-recovery-report-before-condensation). [Preservation audit](../../results/docs-cleanup-wk-cluster-recovery-report-20261010.tar.gz).


## Post-panic preparation report before condensation

# Whole-image batch

Completed `212020`: **13,893/20,965 compiled; 2,829 own-body admitted; 2,602 closure-complete**. Delta: compiled 0; admitted +20 (21 gained/one lost); closed +18 (18 gained/zero lost). Attribution unavailable; all-eBPF boot/BusyBox untested.

Active `wk-20261010T001808Z`: **13,851 compiled**, -42 (17 gained/59 lost). Losses: 58 typed CPU/context storage, one BPF stack (U). Eight formerly admitted/five closed fail compilation; full admission/closure pending. [Causes](../../results/wk-20261010T001808Z/compiler-clusters.json.gz), [names/delta](../../results/wk-20261010T001808Z/compiler-function-delta.json.gz), [ELF audit](../../results/wk-20261010T001808Z/compiled-object-audit.json.gz).

Ready checkpoint: **1,854/7,810 originals own-body admitted**; cohort delta -2 (12 gained/14 lost): nine own-body stops (eight offset rejections/one without terminating diagnostic), five unmeasured. Seven auxiliary loads: six admitted. 7,305 reused raw verdicts plus 512 new KVM records; 7,782 reusable, 35 saturated logs uncached. Remaining overlap loads await full batch. [Summary/audit](../../results/wk-ready-stock-20261010/summary.json.gz), [named losses](../../results/wk-ready-stock-20261010/cohort-losses.json.gz). Full delta pending.

Compilation gains: **13/17 load attempts: one own-body admitted; 12 unmeasured**. Nine dependency stops: 9.554s; verdicts reusable. `mod_node_page_state` blocks six and `down_write` one (U); two open-group loads lack compiled callees. [Coverage](../../results/wk-compile-gains-stock-20261010/compilation-gain-coverage.json.gz), [observed callees](../../results/wk-compile-gains-stock-20261010/observed-load-symbols.json.gz). [Earlier three](../../results/wk-newly-compiled-stock-20261010/summary.json.gz) unmeasured: open groups/callee ABI stop (one saturated log).

Active graph: 9,072 compiled roots reach uncompiled callees; 9,098 reach missing/unavailable/indirect dependencies (overlap). Blockers: `sized_strscpy` 8,752 (P); `__ebpfos_bound_apic_call_read` 8,737 (unavailable, SC); `copy_from_kernel_nofault` 8,737 (P); `_prb_read_valid` 8,734 (U); `__mod_zone_page_state` 8,733 (U). [Full rank/checks](../../results/wk-20261010T001808Z/compilation-dependency-ranking.json.gz).

| Current compilation cause | Functions | Owner |
|---|---:|---|
| assembly: typed CPU/context storage binding required | 3675 | U |
| types: unresolved indirect call targets before BPF codegen | 2168 | SC |
| assembly: opcode=TRAP; instruction or operand lowering required | 223 | P |
| assembly: Linux exception recovery (MOVSB, type 3) | 129 | P |
| codegen: unimplemented opcode | 106 | U |

Canonical LLVM 18.1.3 IR/BTF; stock `2d3e88d9f` KVM, unchanged limits. Named-global success counts despite later callee rejection; statics use caller context. Missing bodies/bindings/interrupted checks unmeasured; no placeholders/entry execution.

| Completed-run cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9334 | P/U/V/SC (callees) |
| assembly: typed CPU/context storage binding required | 3609 | U |
| types: unresolved indirect call targets before BPF codegen | 2168 | SC |
| assembly: opcode=TRAP; instruction or operand lowering required | 228 | P |
| verifier_limit: The sequence of # jumps is too complex. | 196 | U |
| loop_bound: infinite loop detected at insn # | 187 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 165 | V |
| verifier stopped at memory store without diagnostic | 148 | U |
| codegen: unimplemented opcode | 106 | U |

Completed loss: `bpf_prog_ksym_find` unmeasured: driver 8,193 jumps before its 15-instruction body (U); no closure loss. Blockers: `sized_strscpy` 8,941 (P); `__ebpfos_bound_apic_call_read` 8,923 (unavailable, SC); `copy_from_kernel_nofault` 8,923 (P); `_prb_read_valid` 8,920 (U); `ktime_get_with_offset` 8,918 (SC); sets overlap.

**Open:** bodies/bindings/edges, all-eBPF execution/timing. [Completed diagnostics](../../results/wk-20261009T212020Z.tar.gz). P9: 74 tests pass; scoped deltas join source names ([scope audit](../../results/wk-ready-stock-20261010/cohort-scope-control.json.gz)); preparation complete: 14,004 load candidates, 10,208 reused verdicts/3,796 KVM loads. A [guest memory panic](../lessons/guest-memory-without-host-oom.md) left missing records for individual retries; full delta/timing pending. Completed checkpoint objects/units deleted. Timing: compilation/preparation/verdict/audit. Compressed cache: host scratch; raw: shared disk. Two-function KVM: cold 1.864s, warm 0.009s (bounded). [12 unchanged load preparations](../../results/wk-cache-preparation-controls-20261010/result.json.gz): 1.584s, identical ELF, zero compiler/KVM calls (bounded). WK alone runs full batches.

[Full report/rounds](2026-10-10-wk-whole-kernel-rounds.md#compilation-gain-stock-report-before-condensation). [Preservation audit](../../results/docs-cleanup-wk-gain-stock-report-20261010.tar.gz).


## Completed 001808 report before condensation

# Whole-image batch

Last completed run: compiled **13851/20,965**; own-body admitted **2813/20,965**; closure-complete **2605/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled -42 (17 gained/59 lost); own-body admitted -16 (37 gained/53 lost); closure-complete +3 (23 gained/20 lost). No per-rule attribution.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Initial compile-cache population: 11315.8s before reporting/audit; 10208 reused stock loads, 3796 new KVM loads. Cached raw logs undergo the same named-body/closure audit.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9309 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3711 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 252 | P |
| verifier_limit: The sequence of # jumps is too complex. | 214 | U |
| loop_bound: infinite loop detected at insn # | 185 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 171 | V |
| verifier stopped at memory store without diagnostic | 146 | U |
| dependency binding unresolved | 134 | SC |
| pointer_provenance: # invalid mem access 'scalar' | 119 | V |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 110 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 108 | V |
| codegen: unimplemented opcode | 106 | U |
| codegen: unsupported argument ABI | 90 | V |
| inline assembly: opcode=STAC; instruction or operand lowering required | 89 | P |
| inline assembly: opcode=OR8mi; instruction or operand lowering required | 82 | P |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 69 | V |
| inline assembly: Linux exception recovery (RDMSR, type 9) | 68 | P |
| verifier_limit: BPF program is too large. Processed # insn | 64 | U |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 63 | V |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8910 (not compiled, P); `__ebpfos_bound_apic_call_read` 8895 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8895 (not compiled, U); `_prb_read_valid` 8892 (not compiled, U); `__mod_zone_page_state` 8891 (not compiled, U). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 14; `rcu_sr_normal_gp_cleanup_work` 11; `ftrace_stub` 9.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261010T001808Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores). Single-pass loop-rule timing queued after initial cache population.


## Cache progress report before condensation

# Whole-image batch

Completed: compiled **13851/20,965**; own-body admitted **2813/20,965**; closure-complete **2605/20,965**. All-eBPF boot/BusyBox untested.

Previous full-run delta (same IR/BTF/guest): compiled -42 (17 gained/59 lost); own-body admitted -16 (37 gained/53 lost); closure-complete +3 (23 gained/20 lost). Per-rule attribution unavailable.

LLVM 18.1.3/canonical IR/BTF; stock Linux `2d3e88d9f` KVM, unchanged limits. Named-global own-body success counts despite later callee load rejection. Real callees stay global; compiler-kept static helpers use caller context. Missing bodies/bindings and pre-body stops are unmeasured; no placeholders or entry execution.

Initial cache population: 11315.8s before reporting/audit; 10208 reused stock loads/3796 new KVM loads. Cached logs: identical named-body/closure audit. Single-pass trial `033216` interrupted after 728.4s at 21,321/21,322 compile rows by a zero-byte generated cache output; repaired `putname` completes compilation, but admission timing remains unmeasured. Cache output recovery and executable modes repaired; newer compiler batch `035509` active.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9309 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3711 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 252 | P |
| verifier_limit: The sequence of # jumps is too complex. | 214 | U |
| loop_bound: infinite loop detected at insn # | 185 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 171 | V |
| verifier stopped at memory store without diagnostic | 146 | U |
| dependency binding unresolved | 134 | SC |
| pointer_provenance: # invalid mem access 'scalar' | 119 | V |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 110 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 108 | V |
| codegen: unimplemented opcode | 106 | U |
| codegen: unsupported argument ABI | 90 | V |
| inline assembly: opcode=STAC; instruction or operand lowering required | 89 | P |
| inline assembly: opcode=OR8mi; instruction or operand lowering required | 82 | P |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 69 | V |
| inline assembly: Linux exception recovery (RDMSR, type 9) | 68 | P |
| verifier_limit: BPF program is too large. Processed # insn | 64 | U |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 63 | V |

Callee/binding ranks by blocked compiled functions (overlap): `sized_strscpy` 8910 (not compiled, P); `__ebpfos_bound_apic_call_read` 8895 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8895 (not compiled, U); `_prb_read_valid` 8892 (not compiled, U); `__mod_zone_page_state` 8891 (not compiled, U). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 14; `rcu_sr_normal_gp_cleanup_work` 11; `ftrace_stub` 9.

Owners: U effects/opcodes; V types; P inline assembly (effects with U); SC bindings/CALLX. Closure-complete conjoins source/auxiliary admissions over the recorded graph; open edges block it. `results/wk-20261010T001808Z/summary.json.gz` retains full cause/diagnostic/idiom/callee ranks; adjacent per-function/verdict tables and compressed KVM logs. Completed compiler logs/rows/link records: ZIPs of original gzip members; objects/units discarded. Two completed raw runs retained; historical comparisons kept. Cache repair evidence: `results/wk-cache-faults-20261010/`.

[Full report/rounds](2026-10-10-wk-whole-kernel-rounds.md#completed-001808-report-before-condensation). [Cleanup audit](../../results/docs-cleanup-wk-completed-001808-report-20261010.tar.gz); [CSV](../../experiments/wk-whole-kernel/cleanup-wk-completed-001808-report.csv).


## Cache recovery report before condensation

# Whole-image batch

Completed: compiled **13851/20,965**; own-body admitted **2813/20,965**; closure-complete **2605/20,965**. All-eBPF boot/BusyBox untested.

Previous full-run delta (same IR/BTF/guest): compiled -42 (17 gained/59 lost); own-body admitted -16 (37 gained/53 lost); closure-complete +3 (23 gained/20 lost). Per-rule attribution unavailable.

LLVM 18.1.3/canonical IR/BTF; stock `2d3e88d9f` KVM, unchanged limits. Named-global success counts despite later callee load rejection. Real callees stay global; static compiler helpers use caller context. Missing bodies/bindings and pre-body stops: unmeasured. No placeholders/entry execution.

Initial cache population: 11315.8s before reporting/audit; 10208 reused stock loads/3796 new KVM loads. Cached logs: identical named-body/closure audit. Single-pass trial `033216` interrupted after 728.4s at 21,321/21,322 compile rows by a zero-byte generated cache output; repaired `putname` completes compilation, but admission timing remains unmeasured. Cache output recovery and executable modes repaired; newer compiler batch `035509` active, followed by a separately timed fresh one-plugin comparison.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9309 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3711 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 252 | P |
| verifier_limit: The sequence of # jumps is too complex. | 214 | U |
| loop_bound: infinite loop detected at insn # | 185 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 171 | V |
| verifier stopped at memory store without diagnostic | 146 | U |
| dependency binding unresolved | 134 | SC |
| pointer_provenance: # invalid mem access 'scalar' | 119 | V |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 110 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 108 | V |
| codegen: unimplemented opcode | 106 | U |
| codegen: unsupported argument ABI | 90 | V |
| inline assembly: opcode=STAC; instruction or operand lowering required | 89 | P |
| inline assembly: opcode=OR8mi; instruction or operand lowering required | 82 | P |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 69 | V |
| inline assembly: Linux exception recovery (RDMSR, type 9) | 68 | P |
| verifier_limit: BPF program is too large. Processed # insn | 64 | U |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 63 | V |

Blocked compiled-function ranks (overlap): `sized_strscpy` 8910 (not compiled, P); `__ebpfos_bound_apic_call_read` 8895 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8895 (not compiled, U); `_prb_read_valid` 8892 (not compiled, U); `__mod_zone_page_state` 8891 (not compiled, U). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 14; `rcu_sr_normal_gp_cleanup_work` 11; `ftrace_stub` 9.

Closure-complete conjoins recorded source/auxiliary admissions; open edges block it. `results/wk-20261010T001808Z/summary.json.gz` retains ranks; adjacent per-function/verdict tables and compressed KVM logs. Completed logs/rows/link records: gzip-member ZIPs; objects/units discarded. Two completed raw runs retained; historical comparisons kept. Cache repair evidence: `results/wk-cache-faults-20261010/`.

[Full report/rounds](2026-10-10-wk-whole-kernel-rounds.md#cache-progress-report-before-condensation).
[Cleanup audit](../../results/docs-cleanup-wk-cache-progress-report-20261010.tar.gz); [CSV](../../experiments/wk-whole-kernel/cleanup-wk-cache-progress-report.csv).
