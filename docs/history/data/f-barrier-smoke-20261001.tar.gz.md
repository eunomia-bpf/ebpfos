# f-barrier-smoke-20261001.tar.gz

Recorded 2026-10-10 from `results/f-barrier-smoke-20261001.tar.gz`. Run date 2026-10-01 (name); lane F; stored allocation 8,531,968 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/f-native-entries/README.md](../../../docs/history/toolchain-before-end-state/f-native-entries/README.md):

> The scoped-import repeat at `results/f-l1-scoped-20261001/` retained 4/64
> verified per mode. A generic L1 memory-barrier effect then resolved the
> remaining barrier import in two poll functions; the four-case KVM diagnostic
> at `results/f-barrier-smoke-20261001/` reached the stock verifier, which
> rejected their indirect callback instruction (`unknown opcode 8d`). No poll
> verification or component execution is claimed.

Recorded command/input/tool observations:

- `f-barrier-smoke-20261001/guest.log`: [    0.000000] Linux version 7.1.8-00142-ge8e495f9d4a1-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #25 SMP PREEMPT_DYNAMIC Thu Oct  1 10:27:37 UTC 2026
- `f-barrier-smoke-20261001/eventfd/closure/eventfd_poll/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `f-barrier-smoke-20261001/eventfd/closure/eventfd_poll/bounds-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/f-barrier-smoke-20261001/eventfd/closure/eventfd_poll/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/resul

Observed results (source statements, including failed attempts):

- `f-barrier-smoke-20261001/guest.log`: libbpf: prog 'f_probe_entry': BPF program load failed: Invalid argument
- `f-barrier-smoke-20261001/guest.log`: libbpf: prog 'f_probe_entry': failed to load: -22
- `f-barrier-smoke-20261001/qemu-exit-code.txt`: 1
- `f-barrier-smoke-20261001/guest.log`: [    1.399963] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `f-barrier-smoke-20261001/guest.log`: [    1.803682] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `f-barrier-smoke-20261001.tar.gz:artifact-counts`: regular_files=111
- `f-barrier-smoke-20261001.tar.gz:artifact-counts`: member_bytes=20027819
- `f-barrier-smoke-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=8

The extract contains 5,851 observation/field/table rows from 16 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 111 regular files and read 52 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- f-barrier-smoke-20261001/eventfd/closure/eventfd_poll/eventfd-layout.tsv: no unambiguous named header; cells retained by position, column meanings need review
- f-barrier-smoke-20261001/eventfd/function/eventfd_poll/eventfd-layout.tsv: no unambiguous named header; cells retained by position, column meanings need review
- f-barrier-smoke-20261001/per-function.tsv: no unambiguous named header; cells retained by position, column meanings need review
- f-barrier-smoke-20261001/pipe/closure/pipe_poll/pipe-layout.tsv: no unambiguous named header; cells retained by position, column meanings need review
- f-barrier-smoke-20261001/pipe/function/pipe_poll/pipe-layout.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [f-barrier-smoke-20261001.tar.gz.001.csv](f-barrier-smoke-20261001.tar.gz.001.csv).
