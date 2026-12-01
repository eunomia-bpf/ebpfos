# f-l1-barrier-full-20261001.tar.gz

Recorded 2026-10-10 from `results/f-l1-barrier-full-20261001.tar.gz`. Run date 2026-10-01 (name); workstream F; stored allocation 50,647,040 bytes.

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

Recorded command/input/tool observations:

- `f-l1-barrier-full-20261001/brd/baseline-command.txt`: /usr/bin/python3 /workspaces/repository/tools/componentizer/arch/ebpf/compile.py --source /workspaces/repository/kernel --unit brd --out /workspaces/repository/results/f-l1-barrier-full-20261001/brd/baseline
- `f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/bounds-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -DMODULE -MD -MF /workspaces/reposit

Observed results (source statements, including failed attempts):

- `f-l1-barrier-full-20261001/guest.log`: OPEN_FAIL -95
- `f-l1-barrier-full-20261001/guest.log`: libbpf: failed to find BTF for extern 'refcount_warn_saturate' [28] section: -2
- `f-l1-barrier-full-20261001/qemu-exit-code.txt`: 1
- `f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/object-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -DMODULE -MD -MF /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/brd.d -fpass-plugin=/workspaces/repository/results
- `f-l1-barrier-full-20261001/brd/closure/brd_submit_bio/run-command.txt`: /usr/bin/python3 /workspaces/repository/tools/componentizer/arch/ebpf/compile.py --source /workspaces/repository/kernel --unit brd --out /workspaces/repository/results/f-l1-barrier-full-20261001/brd/closure/brd_submit_bio --plugin /workspaces/repository/results/f-l1-barrier-full-20261001/componentizer_pass.so --imports --plugin /workspaces/repository/results/f-l1-barrier-full-20261001/unit_pass.so --f-mode closure --f-function brd_submit_bio --object --f-entry-section syscall
- `f-l1-barrier-full-20261001.tar.gz:artifact-counts`: member_bytes=305053400
- `f-l1-barrier-full-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=256
- `f-l1-barrier-full-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,247 regular files and read 1,792 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [f-l1-barrier-full-20261001.tar.gz.001.csv](f-l1-barrier-full-20261001.tar.gz.001.csv), [f-l1-barrier-full-20261001.tar.gz.002.csv](f-l1-barrier-full-20261001.tar.gz.002.csv), [f-l1-barrier-full-20261001.tar.gz.003.csv](f-l1-barrier-full-20261001.tar.gz.003.csv), [f-l1-barrier-full-20261001.tar.gz.004.csv](f-l1-barrier-full-20261001.tar.gz.004.csv).
