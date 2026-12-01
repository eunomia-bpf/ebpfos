# A scoped extraction started every function because stdin was ignored

A compiler diagnostic needs its selected function set expressed through the tool's actual interface. Sending an ID to an unused input stream can silently expand a one-function experiment into whole-image extraction, spending shared resources without measuring the intended scope.

## What happened

On 2026-10-10 [5690019f](https://github.com/eunomia-bpf/ebpfos/commit/5690019f) records P passing one inventory ID on stdin to `batch_units`. The tool ignores stdin and defaults to extracting every function. P stopped at ID 5824, removed the redundant derived units and reran with `--select=19292`. No full compilation or load batch resulted. Evidence is `results/p-btc-20261010.tar.gz`, its `extract.log` and `extract-selected.log`, and the [P key-data CSV](../../experiments/p-asm-files/btc-20261010.csv). This workstream did not repeat the extraction.

## Root cause

On 2026-10-10, [75a6a58f](https://github.com/eunomia-bpf/ebpfos/commit/75a6a58fd2b94b2d9b5cded6b7d3729f84b20378)
retained a separate selection failure: an old prepared ID selected
`irq_is_level` instead of `find_irq_entry`. Extraction before whole-image
argument projection also supplied the wrong prototype. The corrected scoped
check uses the actual prepared stages and named BTF global; that Linux entry
loads but never executes. Separate generic KVM fixture pairs supply execution
evidence, and WK's containing delta stays pending.
[Loop report and CSV](../../experiments/v-verifier/LOOP-ARRAY-BOUNDS-20261010.md).

The intended scope lived in the shell input rather than the [tool's `Select` option](../../tools/componentizer/whole_kernel/batch_units.cpp). Its default behavior was valid whole-image preparation; the invocation had not selected the intended original function. The observed excess work was orchestration scope, not a compiler or verifier failure.

## Options and trade-offs

An explicit selection list preserves the original function and limits diagnostic extraction at little effort. Relying on stdin has no effect for this interface. Preparing every function intentionally is useful for WK, but repeats disk/CPU work when a workstream needs one affected body; it establishes no extra admission credit. Changing the tool to reject an unspecified scope would complicate its legitimate whole-image mode and was unnecessary for the demonstrated invocation error. These choices preserve Linux semantics and stock rules and fit [Design P9 and Measurement](../../docs/design.md); they change host work, not compiled-runtime performance.

## Decision and rule location

`batch_units --select` owns selected extraction. [Implementation workstream rules](../history/2026-10-25-implementation-before-organization.md) owns scoped quick checks and the single WK whole-image run. No new product gate or compilation rule was added.

## Notice it early

Read the actual CLI and inspect the first selected output/name before starting extraction. Keep the requested original name, selected inventory ID and actual output scope distinct. Retain an accidentally broad partial log separately from the completed selected control.

Join IDs to their actual inventory and inspect the emitted BTF name. The [Ready-unit selection/CSVs](../experiments/wk/wk-ready-shared-fields-20261026-wave36/analysis.md) found 39 canonical originals, 35 compiled, beyond the original-count ordinal limit; both frozen lists have zero eligibility losses when all ready compiled units are considered. These host selection checks are not BPF admission or binding replays. Preserve
the pass order used by the containing whole-image recipe; selecting a name
correctly cannot repair extraction at the wrong prototype stage.

## Related lessons

[Per-function units](per-function-compilation.md), [prepared inventory identity](px2-prepared-inventory.md), [duplicate image batches](../../docs/dev/lessons/duplicate-image-batches.md), [shared disk pressure](../../docs/dev/lessons/disk-pressure.md).

## Configured source selection recurrence, October26

The [mixed inode/socket exec check and CSVs](../archive/experiments/rt-linking/object-exec-20261026/analysis.md)
initially chose `net/socket.c` for `sock_no_mmap`, which is defined in
`net/core/sock.c`. Extraction stopped on the wrong unit's `.BTF_ids` assembly
before any version executed. The existing configured archive source index
selects the defining unit and its actual compiler recipe; the two-unit,
two-generation module then builds without changing any assembly rule.
Keep the failed input separate from a compiler limitation. The defining
configured object, rather than a plausible subsystem filename, supplies the
source selection. Raw attempts remain in `results/rt-object-exec-20261026-01/`
and `-02/`.

## Original/prepared inventory recurrence, 2026-10-11

The [GS arithmetic control/CSVs](../archive/experiments/u-imports/percpu-arithmetic-20261011.md)
used WK prepared IDs 4686/4687 against the original canonical module. They
selected `account_process_tick`/`account_idle_ticks`, not the requested
accounting globals. Selection remained scoped to two bodies; it did not
start a full batch. Corrected `--select-function` extraction finds original
IDs 4679/4680 for `account_user_time`/`account_guest_time`; both then compile
and independently admit in KVM. The mistaken and corrected manifests/logs
remain in `results/u-percpu-arithmetic-20261011/`. Inventory IDs identify a
particular prepared module, while names permit the intended cross-stage
join. Selected preparation is diagnostic; WK still owns containing-image
facts and its all-writer analysis.

## Dependency rows are not module members, October15

The [V typed-input comparison/CSVs](../../experiments/v-verifier/TYPED-INPUT-ALLOCATION-20261015.md) initially excluded all6935 rows of WK's raw scheduler dependency table from its native boundary. That incorrectly excluded outside callees such as bpf_trace_run1 and kfree;122 paired diagnostic loads consequently encountered missing bindings. The corrected boundary excludes the827 originals selected by the module manifest, retaining all actual outside native contracts. Its122 paired loads show advanced0/admitted0/lost0; one additional original has a common assembly refusal. Dependency/support rows remain evidence, but cannot define original module membership. The first guest remains diagnostic; raw: results/v-typed-input-allocation-20261015/kvm/1.tar.gz and2.tar.gz.
