# p-bsr-portable-20261002.tar.gz

Header audit, 2026-10-10: 23 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive is retained for a complete reread. See [p-bsr-portable-20261002.tar.gz.header-audit.csv](p-bsr-portable-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/p-bsr-portable-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 127,721,472 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-planner/bit-scan/global-release.md](../../../experiments/p-planner/bit-scan/global-release.md):

> `global_preflight.py` compared the round-16 table with the same table plus
> `ir_bsr32`/`ir_bsr64` on M2's saved 50,585-function Clang 18.1.3 LTO
> inventory. It released 57 direct-call closures: 56 in vmlinux and brd's
> `init_module`. `released-functions.tsv` records their exact IDs and former
> blocking functions in `results/p-bsr-portable-20261002/preflight-release/`.

From [experiments/p-planner/bit-scan/summary.md](../../../experiments/p-planner/bit-scan/summary.md):

> In the fixed 139-candidate round with the round-16 descriptor IDs and LLVM
> 18.1.3, **35/139** emitted BPF ELF with either the `ctlz` or the width-halving
> rule. All 139 lowered; neither rerun attempted verifier admission or
> takeover. The extra `null_blk` module in the old 140-row table lacks saved
> x86 IR and is excluded. No common candidate changed codegen status. Raw
> coverage and logs: `results/p-bsr-portable-20261002/whole-tree-18/`.

Recorded command/input/tool observations:

- `p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/codegen-command.txt`: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/bound.ll -o /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/component.o
- `p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/bind-command.txt`: opt -load-pass-plugin=/workspaces/repository/results/p-planner-20261001/u-bound.so -passes=u-bound-imports,verify -S /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/lowered.ll -o /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/bound.ll
- `p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/abi-command.txt`: opt -load-pass-plugin=/workspaces/repository/results/p-planner-20261001/arena_abi_pass.so -passes=ebpfos-arena-abi,verify -S /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/abi-linked.ll -o /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/lowered.ll
- `p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/lower-command.txt`: opt -load-pass-plugin=/workspaces/repository/results/p-bsr-portable-20261002/pass18.so -passes=p-x86-closure,globaldce,p-x86-lower,p-x86-aggregate-imports,p-x86-variadic-imports,globaldce,verify -S /workspaces/repository/results/p-x86-20261001/round-0/sources/drivers/thermal/intel/x86_pkg_temp_thermal/source.ll -o /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/pre-abi.ll
- `p-bsr-portable-20261002/whole-tree-18/components/drivers/block/brd/codegen-command.txt`: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/block/brd/bound.ll -o /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/block/brd/component.o
- `p-bsr-portable-20261002/whole-tree-18/components/drivers/block/brd/bind-command.txt`: opt -load-pass-plugin=/workspaces/repository/results/p-planner-20261001/u-bound.so -passes=u-bound-imports,verify -S /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/block/brd/lowered.ll -o /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/block/brd/bound.ll
- `p-bsr-portable-20261002/whole-tree-18/components/drivers/block/brd/abi-command.txt`: opt -load-pass-plugin=/workspaces/repository/results/p-planner-20261001/arena_abi_pass.so -passes=ebpfos-arena-abi,verify -S /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/block/brd/abi-linked.ll -o /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/block/brd/lowered.ll
- `p-bsr-portable-20261002/whole-tree-18/components/drivers/block/brd/lower-command.txt`: opt -load-pass-plugin=/workspaces/repository/results/p-bsr-portable-20261002/pass18.so -passes=p-x86-closure,globaldce,p-x86-lower,p-x86-aggregate-imports,p-x86-variadic-imports,globaldce,verify -S /workspaces/repository/results/p-x86-20261001/round-0/sources/drivers/block/brd/source.ll -o /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/block/brd/pre-abi.ll

Observed results (source statements, including failed attempts):

- `p-bsr-portable-20261002/whole-tree-18/components/drivers/block/brd/codegen.log`: error: kernel/include/linux/highmem.h:543:2: in function brd_submit_bio void (ptr): A call to built-in function 'memcpy' is not supported.
- `p-bsr-portable-20261002/whole-tree-18/components/drivers/block/brd/codegen.log`: error: kernel/include/linux/highmem.h:553:2: in function brd_submit_bio void (ptr): A call to built-in function 'memcpy' is not supported.
- `p-bsr-portable-20261002/whole-tree-18/components/drivers/block/brd/codegen.log`: error: kernel/drivers/block/brd.c:163:4: in function brd_submit_bio void (ptr): A call to built-in function 'memset' is not supported.
- `p-bsr-portable-20261002/whole-tree-18/components/drivers/block/brd/codegen.log`: <inline asm>:1:6: error: invalid register/token name
- `p-bsr-portable-20261002/released-brd-kvm-run.log`: guest=1 verified=0
- `p-bsr-portable-20261002/released-brd-kvm-run.log`: total=1 bpf=1 verified=0
- `p-bsr-portable-20261002/released-vmlinux-kvm-run.log`: guest=1 verified=18
- `p-bsr-portable-20261002/released-vmlinux-kvm-run.log`: total=56 bpf=52 verified=18
- `p-bsr-portable-20261002/released-brd-run.log`: total=1 bpf=1 verified=0
- `p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/bind-command.txt`: opt -load-pass-plugin=/workspaces/repository/results/p-planner-20261001/u-bound.so -passes=u-bound-imports,verify -S /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/lowered.ll -o /workspaces/repository/results/p-bsr-portable-20261002/whole-tree-18/components/drivers/thermal/intel/x86_pkg_temp_thermal/bound.ll
- `p-bsr-portable-20261002/preflight/top-forms.tsv`: small_rows[34].status=descriptor_needed
- `p-bsr-portable-20261002/preflight/top-forms.tsv`: small_rows[35].status=other_assembly
- `p-bsr-portable-20261002/preflight/top-forms.tsv`: small_rows[36].status=typed_pointer_proof_needed
- `p-bsr-portable-20261002/preflight/top-forms.tsv`: small_rows[37].status=other_assembly
- `p-bsr-portable-20261002/preflight/top-forms.tsv`: small_rows[38].status=descriptor_needed
- `p-bsr-portable-20261002/preflight/top-forms.tsv`: small_rows[39].status=typed_pointer_proof_needed

The extract contains 62,636 observation/field/table rows from 191 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,833 regular files and read 2,042 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-bsr-portable-20261002.tar.gz.001.csv](p-bsr-portable-20261002.tar.gz.001.csv), [p-bsr-portable-20261002.tar.gz.002.csv](p-bsr-portable-20261002.tar.gz.002.csv), [p-bsr-portable-20261002.tar.gz.003.csv](p-bsr-portable-20261002.tar.gz.003.csv), [p-bsr-portable-20261002.tar.gz.004.csv](p-bsr-portable-20261002.tar.gz.004.csv), [p-bsr-portable-20261002.tar.gz.005.csv](p-bsr-portable-20261002.tar.gz.005.csv), [p-bsr-portable-20261002.tar.gz.006.csv](p-bsr-portable-20261002.tar.gz.006.csv), [p-bsr-portable-20261002.tar.gz.007.csv](p-bsr-portable-20261002.tar.gz.007.csv), [p-bsr-portable-20261002.tar.gz.008.csv](p-bsr-portable-20261002.tar.gz.008.csv), [p-bsr-portable-20261002.tar.gz.009.csv](p-bsr-portable-20261002.tar.gz.009.csv).
