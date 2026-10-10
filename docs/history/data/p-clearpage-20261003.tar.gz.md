# p-clearpage-20261003.tar.gz

Recorded 2026-10-10 from `results/p-clearpage-20261003.tar.gz`. Run date 2026-10-03 (name); lane P; stored allocation 141,275,136 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-planner/clear-page4k/STATUS.md](../../../experiments/p-planner/clear-page4k/STATUS.md):

> - Generic P lowering recognizes the x86 alternative whose three machine paths zero a page. For a zero accumulator and constant 4 KiB length, it emits 512 volatile 64-bit zero stores. Empty compiler barriers retain the asm memory clobber; a matched, otherwise unused `rsp` read/write round trip is removed. Other lengths remain unmapped.
> - Complete paired **1,021-function** matching-image run at pinned pass revision `fc427490`, Clang/LLVM 18.1.3: control **156 BPF / 21 stock-verifier admissions**; candidate **158 BPF / 22 admissions**. Exactly `kernel_init_pages` (new compilation and admission) and `prep_new_page` (new compilation, missing `init_top_pgt` BTF) changed. X86-preflight blocked roots: 808→806. The pipe-write slice moves 3→4 compiled and remains 1/16 admitted.
> - Both arms used the same image SHA-256 `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d` and IR SHA-256 `78cdf31a8f05abd236b3607f3e3b1c6874389b6a7c715ced440fee2b116eaa69`. Each ran two real four-vCPU KVM batches; every guest exited 0 and reached `F_GUEST_END`. Raw coverage, objects, compiler diagnostics and guest logs: `results/p-clearpage-20261003/{control,final}/`.
> - `kernel_init_pages` admitted through a synthetic load probe with zero `numpages`, so this does not show page clearing in a live call. There is no composed takeover; arena isolation is not verification. Next: typed native page-state import or handle for `prep_new_page`, then the remaining pipe-write slice blockers.

Recorded command/input/tool observations:

- `p-clearpage-20261003/control/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `p-clearpage-20261003/control/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `p-clearpage-20261003/control/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-clearpage-20261003/control/work/3551/abi.bc -o /workspaces/repository/results/p-clearpage-20261003/control/objects/3551.o
- `p-clearpage-20261003/control/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-clearpage-20261003/control/work/6345/abi.bc -o /workspaces/repository/results/p-clearpage-20261003/control/objects/6345.o
- `p-clearpage-20261003/control/work/3162/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-clearpage-20261003/control/work/3162/abi.bc -o /workspaces/repository/results/p-clearpage-20261003/control/objects/3162.o
- `p-clearpage-20261003/control/work/14314/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-clearpage-20261003/control/work/14314/abi.bc -o /workspaces/repository/results/p-clearpage-20261003/control/objects/14314.o
- `p-clearpage-20261003/control/work/11507/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-clearpage-20261003/control/work/11507/abi.bc -o /workspaces/repository/results/p-clearpage-20261003/control/objects/11507.o
- `p-clearpage-20261003/control/work/3404/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-clearpage-20261003/control/work/3404/abi.bc -o /workspaces/repository/results/p-clearpage-20261003/control/objects/3404.o

Observed results (source statements, including failed attempts):

- `p-clearpage-20261003/control/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-clearpage-20261003/control/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-clearpage-20261003/control/guests/0/guest.log`: OPEN_FAIL -2
- `p-clearpage-20261003/control/guests/0/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `p-clearpage-20261003/control-driver.log`: guest=1 verified=11
- `p-clearpage-20261003/control-driver.log`: guest=2 verified=21
- `p-clearpage-20261003/control-driver.log`: total=1021 bpf=156 verified=21
- `p-clearpage-20261003/final-driver.log`: guest=1 verified=11
- `p-clearpage-20261003/final-driver.log`: guest=2 verified=22
- `p-clearpage-20261003/final-driver.log`: total=1021 bpf=158 verified=22
- `p-clearpage-20261003/final/machine-table.tsv`: counts.kind.intrinsic=2
- `p-clearpage-20261003/final/machine-table.tsv`: counts.kind.module_asm=384
- `p-clearpage-20261003/final/machine-table.tsv`: counts.call_kind.call=563
- `p-clearpage-20261003/final/machine-table.tsv`: counts.call_kind.callbr=11
- `p-clearpage-20261003/final/machine-table.tsv`: counts.call_kind.module=384
- `p-clearpage-20261003/final/p-build.log`: candidate P pass from /tmp/p-clear-4k-barrier.cpp

The extract contains 126,031 observation/field/table rows from 134 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,470 regular files and read 4,746 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-clearpage-20261003/control/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-clearpage-20261003/control/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-clearpage-20261003/control/work/12813/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-clearpage-20261003/control/work/12456/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-clearpage-20261003/control/work/13260/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-clearpage-20261003/control/work/4466/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-clearpage-20261003/control/work/11923/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-clearpage-20261003/control/work/6430/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

120 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [p-clearpage-20261003.tar.gz.001.csv](p-clearpage-20261003.tar.gz.001.csv), [p-clearpage-20261003.tar.gz.002.csv](p-clearpage-20261003.tar.gz.002.csv), [p-clearpage-20261003.tar.gz.003.csv](p-clearpage-20261003.tar.gz.003.csv), [p-clearpage-20261003.tar.gz.004.csv](p-clearpage-20261003.tar.gz.004.csv), [p-clearpage-20261003.tar.gz.005.csv](p-clearpage-20261003.tar.gz.005.csv), [p-clearpage-20261003.tar.gz.006.csv](p-clearpage-20261003.tar.gz.006.csv), [p-clearpage-20261003.tar.gz.007.csv](p-clearpage-20261003.tar.gz.007.csv), [p-clearpage-20261003.tar.gz.008.csv](p-clearpage-20261003.tar.gz.008.csv), [p-clearpage-20261003.tar.gz.009.csv](p-clearpage-20261003.tar.gz.009.csv), [p-clearpage-20261003.tar.gz.010.csv](p-clearpage-20261003.tar.gz.010.csv), [p-clearpage-20261003.tar.gz.011.csv](p-clearpage-20261003.tar.gz.011.csv), [p-clearpage-20261003.tar.gz.012.csv](p-clearpage-20261003.tar.gz.012.csv), [p-clearpage-20261003.tar.gz.013.csv](p-clearpage-20261003.tar.gz.013.csv).
