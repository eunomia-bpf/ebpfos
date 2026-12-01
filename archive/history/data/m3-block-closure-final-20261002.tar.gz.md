# m3-block-closure-final-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-block-closure-final-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M3; stored allocation 1,642,496 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/batch/STATUS.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/batch/STATUS.md):

> - Input: all 18 char/block/net rows in `archive/experiments/p-planner/coverage.tsv`, plus explicitly requested `drivers/block/null_blk`: 19 candidate rows, 12 distinct Linux C files. Planner SHA-256 is in raw `inputs.txt`.
> - Shared build: `.build/kernel-x86_64`; enabled `CONFIG_BLK_DEV_RAM=m` and `CONFIG_BLK_DEV_NULL_BLK=m` (which selects `CONFIG_CONFIGFS_FS=m`), then built `bzImage` and modules. Build evidence: `results/m3-batch-raise-20261001/build/`.
> - Compiler: Ubuntu clang 18.1.3. KVM guest: Linux 7.1.8-00157-g70335a992114-dirty, stock BPF verifier; the dirty suffix reflects concurrent kernel work.
> - Result: 9/19 candidate rows emit diagnostic BPF translation-unit objects; 6/19 source-derived method packages build, load, and take over live instances with fault fallback and return to native in KVM: `null_fops`, `zero_fops`, `full_fops`, `dummy`, `veth`, `null_blk`.
> - The `null_blk` method package passes although its whole `main.c` BPF object hits a backend error. The table separates `tu_compile` from `package_compile`; only package build + load + takeover count as complete.
> - Incremental cost: zero new effects, zero arch headers, zero per-driver implementation lines. Generic Kbuild metadata reuse and callback closure probing were added. Arena compat execution supplies isolation, not verification.
> - Ranked first failures (candidate rows): `bpf_codegen` 4; `unmapped_method_imports` 3 (`brd_fops` 14 unresolved closure symbols, `rng_chrdev_ops` 18, `mem_fops` 27); `c_frontend` 3 (`__put_user` for `port_fops`, `instruction_pointer` for both random classes); `arch_io` 1; `open_rebinds_fops` 1 (`memory_fops` has no persistent live fd after open); `arch_header` 1. See the table and raw logs for exact symbols.
> - The Kbuild identity and scalar config failures moved to later, observed blockers. The callback closure probe does not produce an admitted package; its unresolved symbols need typed import contracts or existing L1 effects before verifier/KVM can run. `not_run` records that boundary.
> - Raw evidence: `results/m3-batch-raise-20261001/final/` and `results/m3-batch-raise-20261001/final-batch.log`; committed table: `coverage.tsv`.
> - Reproduce with `python3 experiments/modules/batch/run.py --run results/<fresh-run> --build .build/kernel-x86_64 --table experiments/modules/batch/coverage.tsv --prepare-build`.
> - Next: resolve the highest-rank method imports by effect kind, then generate typed frame adapters; `memory_fops` needs a pre-open ownership boundary instead of a live-fd takeover.
> - Generic file-method selection now reports external callbacks and missing frame adapters instead of aborting package generation. Existing char package passed live KVM again; loop/misc and virtio-console remain blocked after finer diagnosis. Raw: `results/m3-file-method-select-20261002/`; summary: `file-method-selection-summary.md`. No additional takeover count.
> - File callbacks now lower and probe independently, and grouped packages require every routed slot. Arch-port char still passes all phases in KVM; x86 char and virtio-console expose per-method import/codegen failures. Raw: `results/m3-file-isolation-final-20261002/`; summary: `file-method-isolation-summary.md`. Count remains 6/19.
> - Same-build C compile-in now resolves external file callbacks through U's symbol index: `noop_llseek` packages build for loop control and misc with no new effects. Live loop control disables seeking on open; misc replaces its fops on open. Char KVM regression passed. Raw: `results/m3-file-import-20261002/`; summary: `file-import-summary.md`. Neither new package was verifier-loaded; live count remains 6/19.
> - The batch `null_blk` fixture now consumes a supplied package through `M3_GENERATED_PACKAGE_DIR`. A known source-derived provider passed verifier, live request takeover, fault fallback and return to native through that input in coherent KVM; the generic queue_rq package remains unsupported, so generated-only count stays 5/19. Raw: `results/m3-nullblk-generated-input-2026 [context excerpt ends]

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/batch/block-callback-closure.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/batch/block-callback-closure.md):

> Raw source, closure, import and backend logs:
> `results/m3-block-closure-final-20261002/`. Per-target counts and cost:
> `block-callback-closure.tsv`. Incremental cost: zero new effects, zero arch
> headers, zero driver implementation lines; only generic package diagnostics
> were added. Arena compat, where used elsewhere, supplies isolation rather
> than verification.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m3-block-closure-final-20261002/null_blk/probes/queue_rq/callback-llc.log`: error: kernel/drivers/block/null_blk/main.c:1300:9: in function null_handle_data_transfer i8 (ptr, i64): 0x571dbb537380: i64 = GlobalAddress<ptr @null_transfer> 0, kernel/drivers/block/null_blk/main.c:1300:9 too many arguments
- `m3-block-closure-final-20261002/null_blk/probes/queue_rq/callback-llc.log`: error: <unknown>:0:0: in function null_transfer i8 (ptr, ptr, i32, i32, i1, i64, i1): stack arguments are not supported
- `m3-block-closure-final-20261002/null_blk/probes/queue_rq/callback-llc.log`: error: kernel/include/linux/overflow.h:334:6: in function null_alloc_page ptr (): A call to built-in function '__multi3' is not supported.
- `m3-block-closure-final-20261002/null_blk/probes/queue_rq/callback-llc.log`: error: kernel/include/linux/overflow.h:334:6: in function null_alloc_page ptr (): only small returns supported
- `m3-block-closure-final-20261002/null_blk/probes/queue_rq/callback-llc.log`: error: <unknown>:0:0: in function _printk i32 (ptr, ...): variadic functions are not supported
- `m3-block-closure-final-20261002/drivers_block_brd/probes/submit_bio/callback-llc.log`: error: <unknown>:0:0: in function _printk i32 (ptr, ...): variadic functions are not supported

The extract contains 40 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 76 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [m3-block-closure-final-20261002.tar.gz.key-001.csv](m3-block-closure-final-20261002.tar.gz.key-001.csv).
