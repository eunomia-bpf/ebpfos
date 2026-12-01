# p-clearpage-20261003.tar.gz

Recorded 2026-10-10 from `results/p-clearpage-20261003.tar.gz`. Run date 2026-10-03 (name); workstream P; stored allocation 141,275,136 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/p-planner/clear-page4k/STATUS.md](../../archive/experiments/p-planner/clear-page4k/STATUS.md):

> - Generic P lowering recognizes the x86 alternative whose three machine paths zero a page. For a zero accumulator and constant 4 KiB length, it emits 512 volatile 64-bit zero stores. Empty compiler barriers retain the asm memory clobber; a matched, otherwise unused `rsp` read/write round trip is removed. Other lengths remain unmapped.
> - Complete paired **1,021-function** matching-image run at pinned pass revision `fc427490`, Clang/LLVM 18.1.3: control **156 BPF / 21 stock-verifier admissions**; candidate **158 BPF / 22 admissions**. Exactly `kernel_init_pages` (new compilation and admission) and `prep_new_page` (new compilation, missing `init_top_pgt` BTF) changed. X86-preflight blocked roots: 808→806. The pipe-write slice moves 3→4 compiled and remains 1/16 admitted.
> - Both arms used the same image SHA-256 `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d` and IR SHA-256 `78cdf31a8f05abd236b3607f3e3b1c6874389b6a7c715ced440fee2b116eaa69`. Each ran two real four-vCPU KVM batches; every guest exited 0 and reached `F_GUEST_END`. Raw coverage, objects, compiler diagnostics and guest logs: `results/p-clearpage-20261003/{control,final}/`.
> - `kernel_init_pages` admitted through a synthetic load probe with zero `numpages`, so this does not show page clearing in a live call. There is no composed takeover; arena isolation is not verification. Next: typed native page-state import or handle for `prep_new_page`, then the remaining pipe-write slice blockers.

Recorded command/input/tool observations:

- `p-clearpage-20261003/control/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `p-clearpage-20261003/control/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `p-clearpage-20261003/control/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-clearpage-20261003/control/work/3551/abi.bc -o /workspaces/repository/results/p-clearpage-20261003/control/objects/3551.o

Observed results (source statements, including failed attempts):

- `p-clearpage-20261003/control/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `p-clearpage-20261003/control/guests/0/guest.log`: OPEN_FAIL -2
- `p-clearpage-20261003/control-driver.log`: guest=1 verified=11
- `p-clearpage-20261003/control-driver.log`: guest=2 verified=21
- `p-clearpage-20261003/control-driver.log`: total=1021 bpf=156 verified=21
- `p-clearpage-20261003.tar.gz:artifact-counts`: member_bytes=310060830
- `p-clearpage-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=628
- `p-clearpage-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=10

The extract contains 39,765 observation/field/table rows from 135 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,470 regular files and read 4,747 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-clearpage-20261003.tar.gz.001.csv](p-clearpage-20261003.tar.gz.001.csv), [p-clearpage-20261003.tar.gz.002.csv](p-clearpage-20261003.tar.gz.002.csv), [p-clearpage-20261003.tar.gz.003.csv](p-clearpage-20261003.tar.gz.003.csv), [p-clearpage-20261003.tar.gz.004.csv](p-clearpage-20261003.tar.gz.004.csv).
