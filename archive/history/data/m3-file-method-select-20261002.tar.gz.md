# m3-file-method-select-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-file-method-select-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M3; stored allocation 18,300,928 bytes.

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

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/batch/file-method-selection-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/batch/file-method-selection-summary.md):

> The unchanged `drivers/char/mem.c` package still builds with 13 methods,
> method mask `0xce`, and seven effect imports. Rebuilt against the boot image's
> BTF, it passed the stock verifier and the live `/dev/null`, `/dev/zero`,
> `/dev/full` fault, source and native-return phases in 4-vCPU KVM. Raw output:
> `results/m3-file-method-select-20261002/char-current-kvm/guest.log`;
> build logs and rejected-method manifests are beside it. An initial KVM run
> against stale BTF failed before verifier instruction analysis and is retained
> at `char-kvm/guest.log`.

Recorded command/input/tool observations:

- `m3-file-method-select-20261002/char-current-kvm/guest.log`: [    0.000000] Linux version 7.1.8-00207-g08c45997813a-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #67 SMP PREEMPT_DYNAMIC Fri Oct  2 01:29:45 UTC 2026
- `m3-file-method-select-20261002/char-current-kvm/command.txt`: image=/workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage
- `m3-file-method-select-20261002/char-current-kvm/command.txt`: build=/workspaces/repository/.build/kernel-x86_64
- `m3-file-method-select-20261002/char-kvm/guest.log`: [    0.000000] Linux version 7.1.8-00207-g08c45997813a-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #67 SMP PREEMPT_DYNAMIC Fri Oct  2 01:29:45 UTC 2026
- `m3-file-method-select-20261002/char-kvm/command.txt`: image=/workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage
- `m3-file-method-select-20261002/char-kvm/command.txt`: build=/workspaces/repository/.build/kernel-x86_64

Observed results (source statements, including failed attempts):

- `m3-file-method-select-20261002/vconsole/llc.log`: error: kernel/drivers/char/virtio_console.c:838:8: in function port_fops_write i64 (ptr, ptr, i64, ptr): 0x5f3f649182b0: i64 = GlobalAddress<ptr @__send_to_port> 0, kernel/drivers/char/virtio_console.c:838:8 too many arguments
- `m3-file-method-select-20261002/vconsole/llc.log`: error: kernel/drivers/char/virtio_console.c:838:8: in function ops_provider i32 (ptr): 0x5f3f64931460: i64 = GlobalAddress<ptr @__send_to_port> 0, kernel/drivers/char/virtio_console.c:838:8 @[ results/m3-file-method-select-20261002/vconsole/wrapper.c:35:57 ] too many arguments
- `m3-file-method-select-20261002/vconsole/single/write/llc.log`: error: kernel/drivers/char/virtio_console.c:838:8: in function port_fops_write i64 (ptr, ptr, i64, ptr): 0x5c3495b33400: i64 = GlobalAddress<ptr @__send_to_port> 0, kernel/drivers/char/virtio_console.c:838:8 too many arguments
- `m3-file-method-select-20261002/vconsole/single/write/llc.log`: error: kernel/drivers/char/virtio_console.c:838:8: in function ops_provider i32 (ptr): 0x5c3495b33d30: i64 = GlobalAddress<ptr @__send_to_port> 0, kernel/drivers/char/virtio_console.c:838:8 @[ results/m3-file-method-select-20261002/vconsole/single/write/wrapper.c:34:57 ] too many arguments
- `m3-file-method-select-20261002/char-current-kvm/qemu-exit-code.txt`: 1
- `m3-file-method-select-20261002/char-current-kvm/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-file-method-select-20261002/char-current-kvm/guest.log`: [    0.372799] Kernel command line: console=ttyS0 init=/init panic=-1
- `m3-file-method-select-20261002/char-current-kvm/guest.log`: M3_FAULT_FALLBACK_PASS name=null linux_entries=6
- `m3-file-method-select-20261002/char-current-kvm/guest.log`: M3_STOCK_VERIFIER_PASS provider_fd=6
- `m3-file-method-select-20261002/char-current-kvm/guest.log`: M3_SOURCE_TAKEOVER_PASS name=null
- `m3-file-method-select-20261002/char-kvm/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-file-method-select-20261002/char-kvm/guest.log`: [    0.424103] Kernel command line: console=ttyS0 init=/init panic=-1
- `m3-file-method-select-20261002/char-kvm/guest.log`: M3_FAULT_FALLBACK_PASS name=null linux_entries=6
- `m3-file-method-select-20261002/char-kvm/guest.log`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `m3-file-method-select-20261002/char-kvm/guest.log`: M3_STOCK_VERIFIER_FAIL size=135 errno=22
- `m3-file-method-select-20261002/misc/unsupported-methods.tsv`: counts.reason.external_callback=1

The extract contains 655 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,339 regular files and read 54 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [m3-file-method-select-20261002.tar.gz.key-001.csv](m3-file-method-select-20261002.tar.gz.key-001.csv).
