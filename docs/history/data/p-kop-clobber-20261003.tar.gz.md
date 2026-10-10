# p-kop-clobber-20261003.tar.gz

Recorded 2026-10-10 from `results/p-kop-clobber-20261003.tar.gz`. Run date 2026-10-03 (name); lane P; stored allocation 129,327,104 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-planner/koperation-call-clobbers.md](../../../experiments/p-planner/koperation-call-clobbers.md):

> Both sets use Clang/LLVM 18.1.3, the same LTO IR, and Linux 7.1.8 image
> SHA-256 `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
> The result is from real four-vCPU KVM guests running that image with the
> stock verifier. Raw coverage and console output:
> `results/p-kop-clobber-20261003/full-corrected/`. Prior coverage:
> `results/m2-busybox-byte-write-20261003/full/coverage.tsv`.
> These are standalone load probes, not composed BusyBox execution. The
> pipe-write slice still has preflight blockers; its one admitted root is
> `rw_verify_area`.

Recorded command/input/tool observations:

- `p-kop-clobber-20261003/full-corrected/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `p-kop-clobber-20261003/full-corrected/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-kop-clobber-20261003/full-corrected/work/3551/abi.bc -o /workspaces/repository/results/p-kop-clobber-20261003/full-corrected/objects/3551.o
- `p-kop-clobber-20261003/full-corrected/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-kop-clobber-20261003/full-corrected/work/6345/abi.bc -o /workspaces/repository/results/p-kop-clobber-20261003/full-corrected/objects/6345.o
- `p-kop-clobber-20261003/full-corrected/work/3162/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-kop-clobber-20261003/full-corrected/work/3162/abi.bc -o /workspaces/repository/results/p-kop-clobber-20261003/full-corrected/objects/3162.o
- `p-kop-clobber-20261003/full-corrected/work/14314/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-kop-clobber-20261003/full-corrected/work/14314/abi.bc -o /workspaces/repository/results/p-kop-clobber-20261003/full-corrected/objects/14314.o
- `p-kop-clobber-20261003/full-corrected/work/11507/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-kop-clobber-20261003/full-corrected/work/11507/abi.bc -o /workspaces/repository/results/p-kop-clobber-20261003/full-corrected/objects/11507.o
- `p-kop-clobber-20261003/full-corrected/work/3404/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-kop-clobber-20261003/full-corrected/work/3404/abi.bc -o /workspaces/repository/results/p-kop-clobber-20261003/full-corrected/objects/3404.o
- `p-kop-clobber-20261003/full-corrected/work/12813/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-kop-clobber-20261003/full-corrected/work/12813/abi.bc -o /workspaces/repository/results/p-kop-clobber-20261003/full-corrected/objects/12813.o

Observed results (source statements, including failed attempts):

- `p-kop-clobber-20261003/full-corrected/guests/1/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-kop-clobber-20261003/full-corrected/guests/1/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-kop-clobber-20261003/full-corrected/guests/1/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `p-kop-clobber-20261003/full-corrected/guests/1/guest.log`: OPEN_FAIL -2
- `p-kop-clobber-20261003/full-corrected/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `p-kop-clobber-20261003/full-corrected/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `p-kop-clobber-20261003/full-corrected/inventory/functions.tsv`: numeric.indirect_calls.count=20774
- `p-kop-clobber-20261003/full-corrected/guests/0/qemu-exit-code.txt`: 0
- `p-kop-clobber-20261003/full-corrected/guests/1/qemu-exit-code.txt`: 0
- `p-kop-clobber-20261003/full-corrected/guests/1/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `p-kop-clobber-20261003/full-corrected/machine-table.tsv`: counts.kind.asm=572
- `p-kop-clobber-20261003/full-corrected/machine-table.tsv`: counts.kind.intrinsic=2
- `p-kop-clobber-20261003/full-corrected/machine-table.tsv`: counts.kind.module_asm=384
- `p-kop-clobber-20261003/full-corrected/machine-table.tsv`: counts.call_kind.call=563
- `p-kop-clobber-20261003/full-corrected/machine-table.tsv`: counts.call_kind.callbr=11
- `p-kop-clobber-20261003/full-corrected/machine-table.tsv`: counts.call_kind.module=384

The extract contains 66,687 observation/field/table rows from 68 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,668 regular files and read 3,114 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-kop-clobber-20261003/full-corrected/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-kop-clobber-20261003/full-corrected/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-kop-clobber-20261003/full-corrected/guests/0/guest.log: 3727271 bytes of text not read
- p-kop-clobber-20261003/full-corrected/work/12813/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-kop-clobber-20261003/full-corrected/work/12456/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-kop-clobber-20261003/full-corrected/work/13260/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-kop-clobber-20261003/full-corrected/work/4466/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-kop-clobber-20261003/full-corrected/work/11923/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

62 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [p-kop-clobber-20261003.tar.gz.001.csv](p-kop-clobber-20261003.tar.gz.001.csv), [p-kop-clobber-20261003.tar.gz.002.csv](p-kop-clobber-20261003.tar.gz.002.csv), [p-kop-clobber-20261003.tar.gz.003.csv](p-kop-clobber-20261003.tar.gz.003.csv), [p-kop-clobber-20261003.tar.gz.004.csv](p-kop-clobber-20261003.tar.gz.004.csv), [p-kop-clobber-20261003.tar.gz.005.csv](p-kop-clobber-20261003.tar.gz.005.csv), [p-kop-clobber-20261003.tar.gz.006.csv](p-kop-clobber-20261003.tar.gz.006.csv), [p-kop-clobber-20261003.tar.gz.007.csv](p-kop-clobber-20261003.tar.gz.007.csv), [p-kop-clobber-20261003.tar.gz.008.csv](p-kop-clobber-20261003.tar.gz.008.csv).
