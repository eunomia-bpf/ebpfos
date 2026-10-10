# z-eventfd-kbuild-20261001.tar.gz

Recorded 2026-10-10 from `results/z-eventfd-kbuild-20261001.tar.gz`. Run date 2026-10-01 (name); lane Z; stored allocation 2,269,184 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/README.md):

> `tools/componentizer/arch/ebpf/compile.py` invokes Clang 18 with `--target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -fpass-plugin=...` against the pinned `include/`, `include/uapi`, an out-of-tree `asm` arch port, and BPF-target generated headers. It records each full command. The build uses 50 `asm-generic` headers and 18 local arch headers (322 lines); the header inventory names them. The generated config selects 64-bit SMP, four CPUs, EVENTFD, tiny RCU/SRCU, and HZ=250. This arch route avoids x86 inline assembly and x86 generated headers. The same LLVM inventory/package pass runs in normal pinned x86 Kbuild (`results/z-eventfd-kbuild-20261001/`). The E2-owned struct is 40 bytes on x86 and 48 bytes on this BPF arch, so migration cannot byte-copy it.

Recorded command/input/tool observations:

- `z-eventfd-kbuild-20261001/command.txt`: Z_COMPONENTIZER_DIR=/workspaces/repository/results/z-eventfd-kbuild-20261001 Z_COMPONENT_PACKAGE=1 make -C results/e2-ir-20261001/pinned-source O=/workspaces/repository/results/z-eventfd-kbuild-20261001/build LLVM=1 KCFLAGS=-fpass-plugin=/workspaces/repository/results/z-eventfd-20261001/componentizer.so -j4 fs/eventfd.o

Observed results (source statements, including failed attempts):

- `z-eventfd-kbuild-20261001/eventfd-layout.tsv`: rows=4
- `z-eventfd-kbuild-20261001/eventfd-package.tsv`: rows=46
- `z-eventfd-kbuild-20261001/eventfd-package.tsv`: counts.kind.definition=4
- `z-eventfd-kbuild-20261001.tar.gz:artifact-counts`: regular_files=1201
- `z-eventfd-kbuild-20261001.tar.gz:artifact-counts`: member_bytes=7407419
- `z-eventfd-kbuild-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=53

The extract contains 856 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,201 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- z-eventfd-kbuild-20261001/eventfd-layout.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [z-eventfd-kbuild-20261001.tar.gz.001.csv](z-eventfd-kbuild-20261001.tar.gz.001.csv).
