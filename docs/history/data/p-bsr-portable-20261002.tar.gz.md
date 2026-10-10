# p-bsr-portable-20261002.tar.gz

Recorded 2026-10-10 from `results/p-bsr-portable-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 127,721,472 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-planner/bit-scan/global-release.md](../../../experiments/p-planner/bit-scan/global-release.md):

> `global_preflight.py` compared the round-16 table with the same table plus
> `ir_bsr32`/`ir_bsr64` on M2's saved 50,585-function Clang 18.1.3 LTO
> inventory. It released 57 direct-call closures: 56 in vmlinux and brd's
> `init_module`. `released-functions.tsv` records their exact IDs and former
> blocking functions in `results/p-bsr-portable-20261002/preflight-release/`.

Recorded command/input/tool observations:

- `p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/codegen-command.txt`: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/bound.ll -o /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/component.o
- `p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/bind-command.txt`: opt -load-pass-plugin=/workspaces/repository/results/p-planner-20261001/u-bound.so -passes=u-bound-imports,verify -S /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/lowered.ll -o /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/bound.ll
- `p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/abi-command.txt`: opt -load-pass-plugin=/workspaces/repository/results/p-planner-20261001/arena_abi_pass.so -passes=ebpfos-arena-abi,verify -S /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/abi-linked.ll -o /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/lowered.ll

Observed results (source statements, including failed attempts):

- `p-bsr-portable-20261002/whole-tree-18/components/drivers/block/brd/codegen.log`: error: kernel/include/linux/highmem.h:543:2: in function brd_submit_bio void (ptr): A call to built-in function 'memcpy' is not supported.
- `p-bsr-portable-20261002/whole-tree-18/components/drivers/block/brd/codegen.log`: error: kernel/include/linux/highmem.h:553:2: in function brd_submit_bio void (ptr): A call to built-in function 'memcpy' is not supported.
- `p-bsr-portable-20261002/released-brd-kvm-run.log`: guest=1 verified=0
- `p-bsr-portable-20261002/released-brd-kvm-run.log`: total=1 bpf=1 verified=0
- `p-bsr-portable-20261002/released-vmlinux-kvm-run.log`: guest=1 verified=18
- `p-bsr-portable-20261002.tar.gz:artifact-counts`: member_bytes=633526760
- `p-bsr-portable-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=144
- `p-bsr-portable-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=18

The extract contains 10,651 observation/field/table rows from 192 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,833 regular files and read 2,043 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- p-bsr-portable-20261002/whole-tree-18/clusters.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-bsr-portable-20261002/preflight-release/units.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-bsr-portable-20261002/preflight-release/released-functions.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-bsr-portable-20261002/preflight/units.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-bsr-portable-20261002.tar.gz.001.csv](p-bsr-portable-20261002.tar.gz.001.csv), [p-bsr-portable-20261002.tar.gz.002.csv](p-bsr-portable-20261002.tar.gz.002.csv), [p-bsr-portable-20261002.tar.gz.header-audit.csv](p-bsr-portable-20261002.tar.gz.header-audit.csv).
