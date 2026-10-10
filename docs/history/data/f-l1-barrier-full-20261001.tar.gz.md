# f-l1-barrier-full-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/f-l1-barrier-full-20261001.tar.gz`. Run date 2026-10-01 (name); lane F; stored allocation 50,647,040 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/f-native-entries/README.md](../../../docs/history/toolchain-before-end-state/f-native-entries/README.md):

> The full post-barrier paired run is `results/f-l1-barrier-full-20261001/`:
> 4/64 verified, 7/64 verifier-rejected, and 53/64 blocked at libbpf open in
> each mode. The per-function verifier reasons rank as pointer/argument type
> (5), then indirect `callx` (2). The leading pre-verifier imports are
> `mutex_lock`/`mutex_unlock` (12 first failures), `.spinlock.text` (7), and
> `__folio_put` (4). These require owned-state lock mapping, IRQ-safe wait/wake
> transactions, and page handles. The current E2/Z/M1 outputs do not yet
> provide a sound pointer-to-handle or pointer-to-arena conversion for every
> boundary, so adding BTF tags alone would misdescribe native pointers.

From [docs/history/toolchain-before-end-state/f-native-entries/STATUS.md](../../../docs/history/toolchain-before-end-state/f-native-entries/STATUS.md):

> - Works: LLVM mode pass and paired arch-port builds for 64 materialized
>   functions across eventfd (14), pipe (42), and brd (8); real four-vCPU KVM
>   load on Linux 7.1.8+ with raw verifier logs.
> - Evidence: `results/f-current-kernel-20261001/guest.log`,
>   `per-function.tsv`, `aggregate.json`; upstream repeat at
>   `results/f-final-20261001/`.
> - Outcome: 4/64 verified in each mode, 5/64 verifier rejected in each mode,
>   55/64 blocked before verification. All five rejections are pointer/argument
>   type failures. Twenty-seven closures grew; none reached verification.
> - Scoped L1 repeat: `results/f-l1-scoped-20261001/` remains 4/64 verified;
>   scoped iterator and file-flag imports lower, but earlier imports block load.
> - Generic barrier effect: kernel `30939ab4c`, arch mapping; four poll probes
>   in `results/f-barrier-smoke-20261001/` reach stock verifier and reject
>   indirect `callx` (`unknown opcode 8d`, 0 processed).
> - Full post-barrier raw: `results/f-l1-barrier-full-20261001/guest.log`,
>   `per-function.tsv`, `aggregate.json` (Linux 7.1.8+, four vCPUs).
>   Each mode: 4/64 verified, 7/64 verifier rejected, 53/64 libbpf open errors.
>   Per-function verifier reasons: 5 pointer/argument, 2 indirect `callx`.
> - Typed boundary probe: `results/f-typed-ctx-field-20261001/guest.log`;
>   existing `arg:ctx` survives a real context field read, and AS1 arguments
>   receive `arg:arena` BTF tags. The arena fixture only passes null.
> - Paired typed rerun: `results/f-typed-full-20261001/guest.log`,
>   `per-function.tsv`, `aggregate.json` (four-vCPU KVM): unchanged 4/64
>   verified, 7/64 verifier rejected, 53/64 libbpf open errors per mode.
>   First import failures: mutex lock/unlock 12, spinlock section 7, folio put 4.
> - Typed poll callback route: `results/f-poll-smoke2-20261001/guest.log`;
>   two indirect `callx` sites become L1 poll effect calls (one eventfd, two
>   pipe queue registrations). Both reach verifier and reject on the synthetic
>   null native file pointer after 4/5 processed instructions. Live queue/wake
>   semantics require the owned-state cut and were not executed.
> - Full route matrix: `results/f-poll-matrix-20261001/` (four-vCPU KVM):
>   both modes 4/64 verified, 7/64 rejected (all pointer/argument), 53/64 open.
> - Awaiting applicable Z spin, W mutex, and M1 foreign-object lowerings for
>   this matrix. M1's generic pass (`76e6705`) has no brd contract or
>   anchor/page lowering; Z and M1 now wait on U's uniform import ABI.
>   Rerun each paired matrix when its source lowering lands. Native AS0
>   pointers cannot be tagged arena.

Recorded command/input/tool observations:

- `f-l1-barrier-full-20261001/brd/baseline-command.txt`: /usr/bin/python3 /workspaces/repository/tools/componentizer/arch/ebpf/compile.py --source /workspaces/repository/kernel --unit brd --out /workspaces/repository/results/f-l1-barrier-full-20261001/brd/baseline
- `f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/bounds-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -DMODULE -MD -MF /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/bounds.d -S /workspaces/repository/kernel/kernel/bounds.c -o /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/bounds.s
- `f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/object-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -DMODULE -MD -MF /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/brd.d -fpass-plugin=/workspaces/repository/results/f-l1-barrier-full-20261001/componentizer_pass.so -fpass-plugin=/workspaces/repository/results/f-l1-barrier-full-20261001/unit_pass.so -c /workspaces/repository/kernel/drivers/block/brd.c -o /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/brd.o
- `f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/rq-offsets-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -DMODULE -MD -MF /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/rq-offsets.d -S /workspaces/repository/kernel/kernel/sched/rq-offsets.c -o /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/rq-offsets.s
- `f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/run-command.txt`: /usr/bin/python3 /workspaces/repository/tools/componentizer/arch/ebpf/compile.py --source /workspaces/repository/kernel --unit brd --out /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_submit_bio --plugin /workspaces/repository/results/f-l1-barrier-full-20261001/componentizer_pass.so --imports --plugin /workspaces/repository/results/f-l1-barrier-full-20261001/unit_pass.so --f-mode closure --f-function brd_submit_bio --object --f-entry-section syscall
- `f-l1-barrier-full-20261001/brd/closure/brd_alloc/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `f-l1-barrier-full-20261001/brd/closure/brd_alloc/bounds-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_alloc/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -DMODULE -MD -MF /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_alloc/bounds.d -S /workspaces/repository/kernel/kernel/bounds.c -o /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_alloc/bounds.s

Observed results (source statements, including failed attempts):

- `f-l1-barrier-full-20261001/guest.log`: OPEN_FAIL -95
- `f-l1-barrier-full-20261001/guest.log`: OPEN_FAIL -2
- `f-l1-barrier-full-20261001/summary-driver.log`: "verifier_rejected": 7,
- `f-l1-barrier-full-20261001/aggregate.json`: counts.closure.verifier_rejected=7
- `f-l1-barrier-full-20261001/qemu-exit-code.txt`: 1
- `f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/object-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -DMODULE -MD -MF /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/brd.d -fpass-plugin=/workspaces/repository/results/f-l1-barrier-full-20261001/componentizer_pass.so -fpass-plugin=/workspaces/repository/results/f-l1-barrier-full-20261001/unit_pass.so -c /workspaces/repository/kernel/drivers/block/brd.c -o /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/brd.o
- `f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/run-command.txt`: /usr/bin/python3 /workspaces/repository/tools/componentizer/arch/ebpf/compile.py --source /workspaces/repository/kernel --unit brd --out /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_submit_bio --plugin /workspaces/repository/results/f-l1-barrier-full-20261001/componentizer_pass.so --imports --plugin /workspaces/repository/results/f-l1-barrier-full-20261001/unit_pass.so --f-mode closure --f-function brd_submit_bio --object --f-entry-section syscall
- `f-l1-barrier-full-20261001/brd/closure/brd_alloc/object-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_alloc/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -DMODULE -MD -MF /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_alloc/brd.d -fpass-plugin=/workspaces/repository/results/f-l1-barrier-full-20261001/componentizer_pass.so -fpass-plugin=/workspaces/repository/results/f-l1-barrier-full-20261001/unit_pass.so -c /workspaces/repository/kernel/drivers/block/brd.c -o /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_alloc/brd.o
- `f-l1-barrier-full-20261001/brd/closure/brd_alloc/run-command.txt`: /usr/bin/python3 /workspaces/repository/tools/componentizer/arch/ebpf/compile.py --source /workspaces/repository/kernel --unit brd --out /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_alloc --plugin /workspaces/repository/results/f-l1-barrier-full-20261001/componentizer_pass.so --imports --plugin /workspaces/repository/results/f-l1-barrier-full-20261001/unit_pass.so --f-mode closure --f-function brd_alloc --object --f-entry-section syscall
- `f-l1-barrier-full-20261001/brd/closure/brd_cleanup/object-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_cleanup/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -DMODULE -MD -MF /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_cleanup/brd.d -fpass-plugin=/workspaces/repository/results/f-l1-barrier-full-20261001/componentizer_pass.so -fpass-plugin=/workspaces/repository/results/f-l1-barrier-full-20261001/unit_pass.so -c /workspaces/repository/kernel/drivers/block/brd.c -o /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_cleanup/brd.o
- `f-l1-barrier-full-20261001/aggregate.json`: counts.closure.libbpf_open_error=53
- `f-l1-barrier-full-20261001/aggregate.json`: counts.closure.verified=4
- `f-l1-barrier-full-20261001/aggregate.json`: counts.function.libbpf_open_error=53
- `f-l1-barrier-full-20261001/aggregate.json`: counts.function.verifier_rejected=7
- `f-l1-barrier-full-20261001/aggregate.json`: counts.function.verified=4

The extract contains 6,395 observation/field/table rows from 253 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,247 regular files and read 1,791 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- f-l1-barrier-full-20261001/per-function.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/fifo_pipe_write/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/do_pipe_flags/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/__se_sys_pipe2/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/pipe_fcntl/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/generic_pipe_buf_try_steal/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/anon_pipe_put_page/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/pipe_resize_ring/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/anon_pipe_read/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/__raw_spin_unlock/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/put_pipe_info/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/__se_sys_pipe/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/pipe_wait_writable/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/pipe_release/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/account_pipe_buffers/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/get_pipe_info/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/pipe_lock/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/pipe_unlock/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/generic_pipe_buf_release/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/anon_pipe_buf_try_steal/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/pipefs_init_fs_context/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/fifo_open/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/round_pipe_size/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/init_pipe_fs/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/__do_pipe_flags/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/pipe_double_lock/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/free_pipe_info/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/pipe_fasync/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/anon_pipe_buf_release/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/pipe_is_unprivileged_user/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/too_many_pipe_buffers_soft/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/anon_pipe_write/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/pipefs_dname/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/fifo_pipe_read/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/pipe_poll/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/wait_for_partner/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/pipe_wait_readable/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/alloc_pipe_info/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/too_many_pipe_buffers_hard/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/create_pipe_files/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/pipe_ioctl/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/do_pipe2/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/closure/generic_pipe_buf_get/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/fifo_pipe_write/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/do_pipe_flags/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/__se_sys_pipe2/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/pipe_fcntl/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/generic_pipe_buf_try_steal/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/anon_pipe_put_page/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/pipe_resize_ring/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/anon_pipe_read/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/__raw_spin_unlock/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/put_pipe_info/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/__se_sys_pipe/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/pipe_wait_writable/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/pipe_release/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/account_pipe_buffers/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/get_pipe_info/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/pipe_lock/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/pipe_unlock/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/generic_pipe_buf_release/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/anon_pipe_buf_try_steal/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/pipefs_init_fs_context/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/fifo_open/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/round_pipe_size/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/init_pipe_fs/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/__do_pipe_flags/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/pipe_double_lock/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/free_pipe_info/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/pipe_fasync/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/anon_pipe_buf_release/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/pipe_is_unprivileged_user/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/too_many_pipe_buffers_soft/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/anon_pipe_write/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/pipefs_dname/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/fifo_pipe_read/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/pipe_poll/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/wait_for_partner/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/pipe_wait_readable/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/alloc_pipe_info/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/too_many_pipe_buffers_hard/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/create_pipe_files/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/pipe_ioctl/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/do_pipe2/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/pipe/function/generic_pipe_buf_get/pipe-inventory.tsv: structured text exceeds the preview; full table extraction pending
- f-l1-barrier-full-20261001/cases.json: structured text exceeds the preview; full table extraction pending

CSV extracts: [f-l1-barrier-full-20261001.tar.gz.key-001.csv](f-l1-barrier-full-20261001.tar.gz.key-001.csv), [f-l1-barrier-full-20261001.tar.gz.key-002.csv](f-l1-barrier-full-20261001.tar.gz.key-002.csv).
