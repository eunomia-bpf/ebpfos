# f-typed-full-20261001.tar.gz

Recorded 2026-10-10 from `results/f-typed-full-20261001.tar.gz`. Run date 2026-10-01 (name); lane F; stored allocation 50,683,904 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/f-native-entries/README.md](../../../docs/history/toolchain-before-end-state/f-native-entries/README.md):

> The paired rerun with this rule and scoped imports is
> `results/f-typed-full-20261001/`: `per-function.tsv` records each of the 128
> mode/function results and its first failure plus processed verifier insns;
> `guest.log` is the raw four-vCPU KVM output. Each mode remains 4/64 verified,
> 7/64 verifier-rejected, and 53/64 blocked at libbpf open. Per-function
> verifier rejections rank as pointer/argument type (5) and indirect `callx`
> (2). The leading first import failures are `mutex_lock`/`mutex_unlock` (12),
> `.spinlock.text` (7), and `__folio_put` (4). No closure-size rejection was
> observed. The unresolved imports need an ownership and handle cut before
> they can use the available L1 lock, wait, page and block effects; M1's block
> effects do not yet have the `brd` anchor/page lowering.

Recorded command/input/tool observations:

- `f-typed-full-20261001/brd/baseline-command.txt`: /usr/bin/python3 /workspaces/repository/tools/componentizer/arch/ebpf/compile.py --source /workspaces/repository/kernel --unit brd --out /workspaces/repository/results/f-typed-full-20261001/brd/baseline
- `f-typed-full-20261001/brd/closure/brd_submit_bio/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `f-typed-full-20261001/brd/closure/brd_submit_bio/bounds-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/f-typed-full-20261001/brd/closure/brd_submit_bio/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -DMODULE -MD -MF /workspaces/repository/result

Observed results (source statements, including failed attempts):

- `f-typed-full-20261001/guest.log`: OPEN_FAIL -95
- `f-typed-full-20261001/guest.log`: libbpf: failed to find BTF for extern 'refcount_warn_saturate' [28] section: -2
- `f-typed-full-20261001/qemu-exit-code.txt`: 1
- `f-typed-full-20261001/brd/closure/brd_submit_bio/object-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/f-typed-full-20261001/brd/closure/brd_submit_bio/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -DMODULE -MD -MF /workspaces/repository/results/f-typed-full-20261001/brd/closure/brd_submit_bio/brd.d -fpass-plugin=/workspaces/repository/results/f-typed-f
- `f-typed-full-20261001/brd/closure/brd_submit_bio/run-command.txt`: /usr/bin/python3 /workspaces/repository/tools/componentizer/arch/ebpf/compile.py --source /workspaces/repository/kernel --unit brd --out /workspaces/repository/results/f-typed-full-20261001/brd/closure/brd_submit_bio --plugin /workspaces/repository/results/f-typed-full-20261001/componentizer_pass.so --imports --plugin /workspaces/repository/results/f-typed-full-20261001/unit_pass.so --f-mode closure --f-function brd_submit_bio --object --f-entry-section syscall
- `f-typed-full-20261001.tar.gz:artifact-counts`: member_bytes=305087320
- `f-typed-full-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=256
- `f-typed-full-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=2

The extract contains 210,809 observation/field/table rows from 340 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,247 regular files and read 1,792 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- f-typed-full-20261001/eventfd/closure/eventfd_ctx_do_read/eventfd-layout.tsv: no unambiguous named header; cells retained by position, column meanings need review
- f-typed-full-20261001/eventfd/closure/eventfd_read/eventfd-layout.tsv: no unambiguous named header; cells retained by position, column meanings need review
- f-typed-full-20261001/eventfd/closure/eventfd_signal_mask/eventfd-layout.tsv: no unambiguous named header; cells retained by position, column meanings need review
- f-typed-full-20261001/eventfd/closure/eventfd_ctx_fdget/eventfd-layout.tsv: no unambiguous named header; cells retained by position, column meanings need review
- f-typed-full-20261001/eventfd/closure/do_eventfd/eventfd-layout.tsv: no unambiguous named header; cells retained by position, column meanings need review
- f-typed-full-20261001/eventfd/closure/eventfd_release/eventfd-layout.tsv: no unambiguous named header; cells retained by position, column meanings need review
- f-typed-full-20261001/eventfd/closure/eventfd_poll/eventfd-layout.tsv: no unambiguous named header; cells retained by position, column meanings need review
- f-typed-full-20261001/eventfd/closure/eventfd_write/eventfd-layout.tsv: no unambiguous named header; cells retained by position, column meanings need review

113 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [f-typed-full-20261001.tar.gz.001.csv](f-typed-full-20261001.tar.gz.001.csv), [f-typed-full-20261001.tar.gz.002.csv](f-typed-full-20261001.tar.gz.002.csv), [f-typed-full-20261001.tar.gz.003.csv](f-typed-full-20261001.tar.gz.003.csv), [f-typed-full-20261001.tar.gz.004.csv](f-typed-full-20261001.tar.gz.004.csv), [f-typed-full-20261001.tar.gz.005.csv](f-typed-full-20261001.tar.gz.005.csv), [f-typed-full-20261001.tar.gz.006.csv](f-typed-full-20261001.tar.gz.006.csv), [f-typed-full-20261001.tar.gz.007.csv](f-typed-full-20261001.tar.gz.007.csv), [f-typed-full-20261001.tar.gz.008.csv](f-typed-full-20261001.tar.gz.008.csv), [f-typed-full-20261001.tar.gz.009.csv](f-typed-full-20261001.tar.gz.009.csv), [f-typed-full-20261001.tar.gz.010.csv](f-typed-full-20261001.tar.gz.010.csv), [f-typed-full-20261001.tar.gz.011.csv](f-typed-full-20261001.tar.gz.011.csv), [f-typed-full-20261001.tar.gz.012.csv](f-typed-full-20261001.tar.gz.012.csv), [f-typed-full-20261001.tar.gz.013.csv](f-typed-full-20261001.tar.gz.013.csv), [f-typed-full-20261001.tar.gz.014.csv](f-typed-full-20261001.tar.gz.014.csv), [f-typed-full-20261001.tar.gz.015.csv](f-typed-full-20261001.tar.gz.015.csv), [f-typed-full-20261001.tar.gz.016.csv](f-typed-full-20261001.tar.gz.016.csv), [f-typed-full-20261001.tar.gz.017.csv](f-typed-full-20261001.tar.gz.017.csv), [f-typed-full-20261001.tar.gz.018.csv](f-typed-full-20261001.tar.gz.018.csv), [f-typed-full-20261001.tar.gz.019.csv](f-typed-full-20261001.tar.gz.019.csv), [f-typed-full-20261001.tar.gz.020.csv](f-typed-full-20261001.tar.gz.020.csv), [f-typed-full-20261001.tar.gz.021.csv](f-typed-full-20261001.tar.gz.021.csv), [f-typed-full-20261001.tar.gz.022.csv](f-typed-full-20261001.tar.gz.022.csv), [f-typed-full-20261001.tar.gz.023.csv](f-typed-full-20261001.tar.gz.023.csv), [f-typed-full-20261001.tar.gz.024.csv](f-typed-full-20261001.tar.gz.024.csv), [f-typed-full-20261001.tar.gz.025.csv](f-typed-full-20261001.tar.gz.025.csv).
