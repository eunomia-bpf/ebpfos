# m3-batch-rebind-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-batch-rebind-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M3; stored allocation 18,677,760 bytes.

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

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/batch/admission-rebind-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/batch/admission-rebind-summary.md):

> Raw logs and manifests: `results/m3-batch-rebind-20261002/baseline-fixed-link/`
> and `results/m3-batch-rebind-20261002/rebound/`. Incremental cost: zero L1
> effects, arch headers or driver-specific lines.

Recorded command/input/tool observations:

- `m3-batch-rebind-20261002/baseline-fixed-link/guest.log`: [    0.000000] Linux version 7.1.8-00230-gf368cbacc312 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #77 SMP PREEMPT_DYNAMIC Fri Oct  2 06:09:19 UTC 2026
- `m3-batch-rebind-20261002/baseline-fixed-link/command.txt`: image=/workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage
- `m3-batch-rebind-20261002/rebound/guest.log`: [    0.000000] Linux version 7.1.8-00230-gf368cbacc312 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #77 SMP PREEMPT_DYNAMIC Fri Oct  2 06:09:19 UTC 2026
- `m3-batch-rebind-20261002/rebound/command.txt`: image=/workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage

Observed results (source statements, including failed attempts):

- `m3-batch-rebind-20261002/baseline-fixed-link/guest.log`: M3_BATCH_LOAD_FAIL name=4-dummy errno=22 verifier_errno=22 truncated=0
- `m3-batch-rebind-20261002/baseline-fixed-link/guest.log`: M3_BATCH_LOAD_FAIL name=5-veth errno=22 verifier_errno=22 truncated=0
- `m3-batch-rebind-20261002/baseline-fixed-link/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-batch-rebind-20261002/baseline-fixed-link/guest.log`: processed 74 insns (limit 1000000) max_states_per_insn 0 total_states 8 peak_states 8 mark_read 0
- `m3-batch-rebind-20261002/baseline-fixed-link/guest.log`: processed 26 insns (limit 1000000) max_states_per_insn 0 total_states 2 peak_states 2 mark_read 0
- `m3-batch-rebind-20261002/rebound/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-batch-rebind-20261002/rebound/guest.log`: M3_BATCH_LOAD_PASS name=0-char fd=3
- `m3-batch-rebind-20261002/rebound/guest.log`: M3_BATCH_LOAD_PASS name=1-drivers_block_loop.c_loop_ctl_fops fd=3
- `m3-batch-rebind-20261002/rebound/guest.log`: M3_BATCH_LOAD_PASS name=2-drivers_char_mem.c_memory_fops fd=3
- `m3-batch-rebind-20261002/rebound/guest.log`: M3_BATCH_LOAD_PASS name=3-drivers_char_misc.c_misc_fops fd=3
- `m3-batch-rebind-20261002/rebound/guest.log`: M3_BATCH_LOAD_PASS name=4-dummy fd=3
- `m3-batch-rebind-20261002/rebound/guest.log`: M3_BATCH_LOAD_PASS name=5-veth fd=3

The extract contains 48 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,179 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m3-batch-rebind-20261002.tar.gz.key-001.csv](m3-batch-rebind-20261002.tar.gz.key-001.csv).
