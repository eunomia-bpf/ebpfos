# m3-batch-raise-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-batch-raise-20261001.tar.gz`. Run date 2026-10-01 (name); lane M3; stored allocation 75,296,768 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/batch/STATUS.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/batch/STATUS.md):

> - Input: all 18 char/block/net rows in `experiments/p-planner/coverage.tsv`, plus explicitly requested `drivers/block/null_blk`: 19 candidate rows, 12 distinct Linux C files. Planner SHA-256 is in raw `inputs.txt`.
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

Recorded command/input/tool observations:

- `m3-batch-raise-20261001/compile-trial3/inputs.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `m3-batch-raise-20261001/compile-trial2/inputs.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `m3-batch-raise-20261001/compile-trial4/inputs.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/mem_fops/command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/mem_fops/arch/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h '-DKBUILD_MODFILE="drivers/char/mem"' '-DKBUILD_BASENAME="mem"' '-DKBUILD_MODNAME="mem"' -D__KBUILD_MODNAME=mem -include /workspaces/repository/tools/componentizer/arch/ebpf/arena-runtime.h -fpass-plugin=/workspaces/repository/results/m3-batch-raise-20261001/compile-trial4/arena_abi_pass.so -MD -MF /workspaces/repository/results/m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/mem_fops/source.d -c /workspaces/repository/kernel/drivers/char/mem.c -o /workspaces/repository/results/m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/mem_fops/source.o
- `m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/mem_fops/arch/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/mem_fops/arch/bounds-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/mem_fops/arch/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/mem_fops/arch/bounds.d -S /workspaces/repository/kernel/kernel/bounds.c -o /workspaces/repository/results/m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/mem_fops/arch/bounds.s
- `m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/mem_fops/arch/ir-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/mem_fops/arch/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/mem_fops/arch/eventfd.d -S -emit-llvm /workspaces/repository/kernel/fs/eventfd.c -o /workspaces/repository/results/m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/mem_fops/arch/eventfd.ll
- `m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/mem_fops/arch/rq-offsets-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/mem_fops/arch/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/mem_fops/arch/rq-offsets.d -S /workspaces/repository/kernel/kernel/sched/rq-offsets.c -o /workspaces/repository/results/m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/mem_fops/arch/rq-offsets.s

Observed results (source statements, including failed attempts):

- `m3-batch-raise-20261001/compile-trial5.tsv`: 19 data rows; columns: kind, candidate, source, shared_build, tu_compile, package_compile, load, takeover, first_failure, evidence
- `m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/port_fops/compile.log`: /workspaces/repository/kernel/drivers/char/mem.c:381:7: error: call to undeclared function '__put_user'; ISO C99 and later do not support implicit function declarations [-Wimplicit-function-declaration]
- `m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/port_fops/compile.log`: /workspaces/repository/kernel/drivers/char/mem.c:381:18: error: call to undeclared function 'inb'; ISO C99 and later do not support implicit function declarations [-Wimplicit-function-declaration]
- `m3-batch-raise-20261001/compile-trial4/class/drivers/char/mem.c/port_fops/compile.log`: /workspaces/repository/kernel/drivers/char/mem.c:401:7: error: call to undeclared function '__get_user'; ISO C99 and later do not support implicit function declarations [-Wimplicit-function-declaration]
- `m3-batch-raise-20261001/final-batch.log`: compile drivers/block/brd.c: pass
- `m3-batch-raise-20261001/final-batch.log`: compile drivers/net/dummy.c: pass
- `m3-batch-raise-20261001/final-batch.log`: compile drivers/net/veth.c: pass
- `m3-batch-raise-20261001/final-batch.log`: compile drivers/char/hw_random/core.c: pass
- `m3-batch-raise-20261001/final-batch.log`: compile drivers/char/mem.c: pass
- `m3-batch-raise-20261001/compile-trial2.log`: compile drivers/block/brd.c: pass
- `m3-batch-raise-20261001/final/dummy-kvm/qemu-exit-code.txt`: 1
- `m3-batch-raise-20261001/final/dummy-kvm/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-batch-raise-20261001/final/dummy-kvm/guest.log`: M2_STOCK_VERIFIER_PASS provider_fd=5
- `m3-batch-raise-20261001/final/dummy-kvm/guest.log`: M2_ORACLE_PASS packets=20 fault_rollback=1 component_entries=22
- `m3-batch-raise-20261001/compile-trial2.tsv`: 19 data rows; columns: kind, candidate, source, shared_build, compile, load, takeover, first_failure, evidence
- `m3-batch-raise-20261001/compile-trial3.tsv`: 19 data rows; columns: kind, candidate, source, shared_build, compile, load, takeover, first_failure, evidence

The extract contains 915 observation/field/table rows from 26 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,427 regular files and read 231 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m3-batch-raise-20261001/compile-trial3/planner-coverage.tsv: structured text exceeds the preview; full table extraction pending
- m3-batch-raise-20261001/compile-trial2/planner-coverage.tsv: structured text exceeds the preview; full table extraction pending
- m3-batch-raise-20261001/compile-trial4/planner-coverage.tsv: structured text exceeds the preview; full table extraction pending
- m3-batch-raise-20261001/compile-trial5/planner-coverage.tsv: structured text exceeds the preview; full table extraction pending
- m3-batch-raise-20261001/compile-trial/planner-coverage.tsv: structured text exceeds the preview; full table extraction pending
- m3-batch-raise-20261001/final/planner-coverage.tsv: structured text exceeds the preview; full table extraction pending

CSV extracts: [m3-batch-raise-20261001.tar.gz.key-001.csv](m3-batch-raise-20261001.tar.gz.key-001.csv).

Extract review: 1 exception/termination observations were recovered from the previously committed CSV at `1ffe4976`, not from a fresh raw read. They remain failed or diagnostic attempts at their original scope. Supplement: [m3-batch-raise-20261001.tar.gz.exceptions.csv](m3-batch-raise-20261001.tar.gz.exceptions.csv).
