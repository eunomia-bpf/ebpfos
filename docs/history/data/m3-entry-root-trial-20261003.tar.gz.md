# m3-entry-root-trial-20261003.tar.gz

Recorded 2026-10-10 from `results/m3-entry-root-trial-20261003.tar.gz`. Run date 2026-10-03 (name); lane M3; stored allocation 24,125,440 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/m3-busybox-set/entry-root-self-pointer.md](../../../docs/history/toolchain-before-end-state/m3-busybox-set/entry-root-self-pointer.md):

> Raw control: `results/r-busybox-root-default-20261003/candidate/` and
> `results/m3-entry-root-trial-20261003/control-targeted/`. Raw candidate:
> `results/m3-entry-root-self-pointer-20261003/full/` (coverage, pinned plugin
> sources, two guest logs). Both guest batches reached `F_GUEST_END` through
> `run-kvm.sh` with `-enable-kvm -smp 4`. The candidate's `root.cpp` is the
> working-tree pass snapshot used for the trial, SHA-256
> `3018a0dab6df4efb15c45a90e97a6b417f05259a5e080146b8145e104f215f3c`;
> `inputs.json` records the pinned F/P/U revision `04fe5fdc` rather than this
> trial pass source. Clang/LLVM 18.1.3; matching image SHA-256
> `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.

Recorded command/input/tool observations:

- `m3-entry-root-trial-20261003/control-targeted/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m3-entry-root-trial-20261003/control-targeted/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-entry-root-trial-20261003/control-targeted/work/6345/abi.bc -o /workspaces/repository/results/m3-entry-root-trial-20261003/control-targeted/objects/6345.o
- `m3-entry-root-trial-20261003/control-targeted/work/14314/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-entry-root-trial-20261003/control-targeted/work/14314/abi.bc -o /workspaces/repository/results/m3-entry-root-trial-20261003/control-targeted/objects/14314.o
- `m3-entry-root-trial-20261003/control-targeted/work/14531/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-entry-root-trial-20261003/control-targeted/work/14531/abi.bc -o /workspaces/repository/results/m3-entry-root-trial-20261003/control-targeted/objects/14531.o
- `m3-entry-root-trial-20261003/control-targeted/work/12117/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-entry-root-trial-20261003/control-targeted/work/12117/abi.bc -o /workspaces/repository/results/m3-entry-root-trial-20261003/control-targeted/objects/12117.o
- `m3-entry-root-trial-20261003/control-targeted/work/13449/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-entry-root-trial-20261003/control-targeted/work/13449/abi.bc -o /workspaces/repository/results/m3-entry-root-trial-20261003/control-targeted/objects/13449.o
- `m3-entry-root-trial-20261003/control-targeted/work/11655/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-entry-root-trial-20261003/control-targeted/work/11655/abi.bc -o /workspaces/repository/results/m3-entry-root-trial-20261003/control-targeted/objects/11655.o
- `m3-entry-root-trial-20261003/control-targeted/work/11647/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-entry-root-trial-20261003/control-targeted/work/11647/callbacks.bc -o /workspaces/repository/results/m3-entry-root-trial-20261003/control-targeted/objects/11647.o

Observed results (source statements, including failed attempts):

- `m3-entry-root-trial-20261003/control-targeted/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m3-entry-root-trial-20261003/control-targeted/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m3-entry-root-trial-20261003/control-targeted/guests/0/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `m3-entry-root-trial-20261003/control-targeted/work/6345/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m3-entry-root-trial-20261003/control-targeted/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `m3-entry-root-trial-20261003/control-targeted/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `m3-entry-root-trial-20261003/control-targeted/inventory/functions.tsv`: numeric.indirect_calls.count=20774
- `m3-entry-root-trial-20261003/control-targeted/guests/0/qemu-exit-code.txt`: 0
- `m3-entry-root-trial-20261003/control-targeted/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `m3-entry-root-trial-20261003/control-targeted/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `m3-entry-root-trial-20261003/self-pointer-targeted/machine-table.tsv`: counts.kind.asm=572
- `m3-entry-root-trial-20261003/self-pointer-targeted/machine-table.tsv`: counts.kind.intrinsic=2
- `m3-entry-root-trial-20261003/self-pointer-targeted/machine-table.tsv`: counts.kind.module_asm=384
- `m3-entry-root-trial-20261003/self-pointer-targeted/machine-table.tsv`: counts.call_kind.call=563
- `m3-entry-root-trial-20261003/self-pointer-targeted/machine-table.tsv`: counts.call_kind.callbr=11
- `m3-entry-root-trial-20261003/self-pointer-targeted/machine-table.tsv`: counts.call_kind.module=384

The extract contains 72,991 observation/field/table rows from 20 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,568 regular files and read 1,528 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m3-entry-root-trial-20261003/control-targeted/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-entry-root-trial-20261003/control-targeted/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-entry-root-trial-20261003/control-targeted/work/4763/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-entry-root-trial-20261003/control-targeted/patterns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-entry-root-trial-20261003/self-pointer-targeted/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-entry-root-trial-20261003/self-pointer-targeted/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-entry-root-trial-20261003/self-pointer-targeted/work/4763/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-entry-root-trial-20261003/self-pointer-targeted/patterns.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [m3-entry-root-trial-20261003.tar.gz.001.csv](m3-entry-root-trial-20261003.tar.gz.001.csv), [m3-entry-root-trial-20261003.tar.gz.002.csv](m3-entry-root-trial-20261003.tar.gz.002.csv), [m3-entry-root-trial-20261003.tar.gz.003.csv](m3-entry-root-trial-20261003.tar.gz.003.csv), [m3-entry-root-trial-20261003.tar.gz.004.csv](m3-entry-root-trial-20261003.tar.gz.004.csv), [m3-entry-root-trial-20261003.tar.gz.005.csv](m3-entry-root-trial-20261003.tar.gz.005.csv), [m3-entry-root-trial-20261003.tar.gz.006.csv](m3-entry-root-trial-20261003.tar.gz.006.csv), [m3-entry-root-trial-20261003.tar.gz.007.csv](m3-entry-root-trial-20261003.tar.gz.007.csv), [m3-entry-root-trial-20261003.tar.gz.008.csv](m3-entry-root-trial-20261003.tar.gz.008.csv), [m3-entry-root-trial-20261003.tar.gz.009.csv](m3-entry-root-trial-20261003.tar.gz.009.csv).
