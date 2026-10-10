# r-busybox-root-default-20261003.tar.gz

Recorded 2026-10-10 from `results/r-busybox-root-default-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 2,289,664 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/busybox-checked-entry-default.md](../../../docs/history/runtime-before-end-state/busybox-checked-entry-default.md):

> | Entry state | BPF objects | Verifier admissions | Raw output |
> | --- | ---: | ---: | --- |
> | Unbound (`--checked-output-root 0`) | 130/1,021 | 20/1,021 | `results/r-busybox-root-paired-20261003/control/` |
> | Checked map, 16 × 4096 bytes (new default) | 130/1,021 | 31/1,021 | `results/r-busybox-root-default-20261003/candidate/` |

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

- `r-busybox-root-default-20261003/candidate/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `r-busybox-root-default-20261003/candidate/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `r-busybox-root-default-20261003/candidate/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-root-default-20261003/candidate/work/6345/abi.bc -o /workspaces/repository/results/r-busybox-root-default-20261003/candidate/objects/6345.o
- `r-busybox-root-default-20261003/candidate/work/14314/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-root-default-20261003/candidate/work/14314/abi.bc -o /workspaces/repository/results/r-busybox-root-default-20261003/candidate/objects/14314.o
- `r-busybox-root-default-20261003/candidate/work/11507/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-root-default-20261003/candidate/work/11507/abi.bc -o /workspaces/repository/results/r-busybox-root-default-20261003/candidate/objects/11507.o
- `r-busybox-root-default-20261003/candidate/work/3404/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-root-default-20261003/candidate/work/3404/abi.bc -o /workspaces/repository/results/r-busybox-root-default-20261003/candidate/objects/3404.o
- `r-busybox-root-default-20261003/candidate/work/13298/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-root-default-20261003/candidate/work/13298/abi.bc -o /workspaces/repository/results/r-busybox-root-default-20261003/candidate/objects/13298.o
- `r-busybox-root-default-20261003/candidate/work/14531/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-root-default-20261003/candidate/work/14531/abi.bc -o /workspaces/repository/results/r-busybox-root-default-20261003/candidate/objects/14531.o

Observed results (source statements, including failed attempts):

- `r-busybox-root-default-20261003/candidate/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-busybox-root-default-20261003/candidate/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-busybox-root-default-20261003/candidate/guests/0/guest.log`: OPEN_FAIL -2
- `r-busybox-root-default-20261003/candidate/guests/0/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `r-busybox-root-default-20261003/candidate/guests/0/qemu-exit-code.txt`: 0
- `r-busybox-root-default-20261003/candidate/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `r-busybox-root-default-20261003/candidate/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `r-busybox-root-default-20261003/candidate/machine-table.tsv`: counts.kind.asm=572
- `r-busybox-root-default-20261003/candidate/machine-table.tsv`: counts.kind.intrinsic=2
- `r-busybox-root-default-20261003/candidate/machine-table.tsv`: counts.kind.module_asm=384
- `r-busybox-root-default-20261003/candidate/machine-table.tsv`: counts.call_kind.call=563
- `r-busybox-root-default-20261003/candidate/machine-table.tsv`: counts.call_kind.callbr=11
- `r-busybox-root-default-20261003/candidate/machine-table.tsv`: counts.call_kind.module=384

The extract contains 68,225 observation/field/table rows from 53 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,321 regular files and read 2,301 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- r-busybox-root-default-20261003/candidate/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-root-default-20261003/candidate/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-root-default-20261003/candidate/work/13260/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-root-default-20261003/candidate/work/4466/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-root-default-20261003/candidate/work/11923/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-root-default-20261003/candidate/work/6430/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-root-default-20261003/candidate/work/14902/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-root-default-20261003/candidate/work/12498/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

48 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [r-busybox-root-default-20261003.tar.gz.001.csv](r-busybox-root-default-20261003.tar.gz.001.csv), [r-busybox-root-default-20261003.tar.gz.002.csv](r-busybox-root-default-20261003.tar.gz.002.csv), [r-busybox-root-default-20261003.tar.gz.003.csv](r-busybox-root-default-20261003.tar.gz.003.csv), [r-busybox-root-default-20261003.tar.gz.004.csv](r-busybox-root-default-20261003.tar.gz.004.csv), [r-busybox-root-default-20261003.tar.gz.005.csv](r-busybox-root-default-20261003.tar.gz.005.csv), [r-busybox-root-default-20261003.tar.gz.006.csv](r-busybox-root-default-20261003.tar.gz.006.csv), [r-busybox-root-default-20261003.tar.gz.007.csv](r-busybox-root-default-20261003.tar.gz.007.csv), [r-busybox-root-default-20261003.tar.gz.008.csv](r-busybox-root-default-20261003.tar.gz.008.csv), [r-busybox-root-default-20261003.tar.gz.009.csv](r-busybox-root-default-20261003.tar.gz.009.csv).
