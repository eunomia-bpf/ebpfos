# m3-entry-cross-root-20261003.tar.gz

Recorded 2026-10-10 from `results/m3-entry-cross-root-20261003.tar.gz`. Run date 2026-10-03 (name); lane M3; stored allocation 39,706,624 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/m3-busybox-set/entry-root-cross-store.md](../../../docs/history/toolchain-before-end-state/m3-busybox-set/entry-root-cross-store.md):

> Raw control: `results/m3-entry-root-self-pointer-20261003/full/`. Raw
> candidate: `results/m3-entry-cross-root-20261003/full/` (coverage, pinned
> plugin sources and two guest logs). Both KVM batches reached `F_GUEST_END`;
> `run-kvm.sh` uses `-enable-kvm -smp 4`. The candidate's `root.cpp` is the
> working-tree pass snapshot used in this trial, SHA-256
> `e9b565b5eafb11040834d575d58d6033e0c68472cdc53ad6174fbf3f8091575f`.
> `inputs.json` records the pinned F/P/U revision `04fe5fdc`; the pass snapshot
> is identified by the source hash above. Clang/LLVM 18.1.3; matching image
> SHA-256 `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.

From [docs/lessons/synthetic-entry-memory.md](../../../docs/lessons/synthetic-entry-memory.md):

> The wide-multiply round emitted `vruntime_eligible` after repairing arithmetic, then rejected its synthetic NULL `cfs_rq`; 101→102 emitted objects remained 12 admitted. On 2026-10-03 50b2c3d5, the self-pointer record, permitted source stores within the same independently bounded root, moving synthetic admissions 31→34 with 130 objects. 2bcaf8a6, the cross-argument record, required an independently checked destination before selecting an escaping input pointer, moving 34→35 admissions. Matching four-vCPU KVM loader batches executed these tests, not compiled BusyBox source calls. Raw: `results/m3-entry-root-self-pointer-20261003/full/` and `results/m3-entry-cross-root-20261003/full/`.

Recorded command/input/tool observations:

- `m3-entry-cross-root-20261003/targeted/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m3-entry-cross-root-20261003/targeted/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-entry-cross-root-20261003/targeted/work/6345/abi.bc -o /workspaces/repository/results/m3-entry-cross-root-20261003/targeted/objects/6345.o
- `m3-entry-cross-root-20261003/targeted/work/14314/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-entry-cross-root-20261003/targeted/work/14314/abi.bc -o /workspaces/repository/results/m3-entry-cross-root-20261003/targeted/objects/14314.o
- `m3-entry-cross-root-20261003/targeted/work/11507/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-entry-cross-root-20261003/targeted/work/11507/abi.bc -o /workspaces/repository/results/m3-entry-cross-root-20261003/targeted/objects/11507.o
- `m3-entry-cross-root-20261003/targeted/work/3404/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-entry-cross-root-20261003/targeted/work/3404/abi.bc -o /workspaces/repository/results/m3-entry-cross-root-20261003/targeted/objects/3404.o
- `m3-entry-cross-root-20261003/targeted/work/13298/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-entry-cross-root-20261003/targeted/work/13298/abi.bc -o /workspaces/repository/results/m3-entry-cross-root-20261003/targeted/objects/13298.o
- `m3-entry-cross-root-20261003/targeted/work/14531/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-entry-cross-root-20261003/targeted/work/14531/abi.bc -o /workspaces/repository/results/m3-entry-cross-root-20261003/targeted/objects/14531.o
- `m3-entry-cross-root-20261003/targeted/work/12117/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-entry-cross-root-20261003/targeted/work/12117/abi.bc -o /workspaces/repository/results/m3-entry-cross-root-20261003/targeted/objects/12117.o

Observed results (source statements, including failed attempts):

- `m3-entry-cross-root-20261003/targeted/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m3-entry-cross-root-20261003/targeted/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m3-entry-cross-root-20261003/targeted/guests/0/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `m3-entry-cross-root-20261003/targeted/guests/0/guest.log`: libbpf: BTF loading error: -22
- `m3-entry-cross-root-20261003/targeted/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `m3-entry-cross-root-20261003/targeted/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `m3-entry-cross-root-20261003/targeted/inventory/functions.tsv`: numeric.indirect_calls.count=20774
- `m3-entry-cross-root-20261003/targeted/guests/0/qemu-exit-code.txt`: 0
- `m3-entry-cross-root-20261003/targeted/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `m3-entry-cross-root-20261003/targeted/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `m3-entry-cross-root-20261003/full/machine-table.tsv`: counts.kind.asm=572
- `m3-entry-cross-root-20261003/full/machine-table.tsv`: counts.kind.intrinsic=2
- `m3-entry-cross-root-20261003/full/machine-table.tsv`: counts.kind.module_asm=384
- `m3-entry-cross-root-20261003/full/machine-table.tsv`: counts.call_kind.call=563
- `m3-entry-cross-root-20261003/full/machine-table.tsv`: counts.call_kind.callbr=11
- `m3-entry-cross-root-20261003/full/machine-table.tsv`: counts.call_kind.module=384

The extract contains 129,905 observation/field/table rows from 64 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,474 regular files and read 3,432 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m3-entry-cross-root-20261003/targeted/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-entry-cross-root-20261003/targeted/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-entry-cross-root-20261003/targeted/patterns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-entry-cross-root-20261003/full/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-entry-cross-root-20261003/full/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-entry-cross-root-20261003/full/work/13260/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-entry-cross-root-20261003/full/work/4466/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-entry-cross-root-20261003/full/work/11923/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

51 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [m3-entry-cross-root-20261003.tar.gz.001.csv](m3-entry-cross-root-20261003.tar.gz.001.csv), [m3-entry-cross-root-20261003.tar.gz.002.csv](m3-entry-cross-root-20261003.tar.gz.002.csv), [m3-entry-cross-root-20261003.tar.gz.003.csv](m3-entry-cross-root-20261003.tar.gz.003.csv), [m3-entry-cross-root-20261003.tar.gz.004.csv](m3-entry-cross-root-20261003.tar.gz.004.csv), [m3-entry-cross-root-20261003.tar.gz.005.csv](m3-entry-cross-root-20261003.tar.gz.005.csv), [m3-entry-cross-root-20261003.tar.gz.006.csv](m3-entry-cross-root-20261003.tar.gz.006.csv), [m3-entry-cross-root-20261003.tar.gz.007.csv](m3-entry-cross-root-20261003.tar.gz.007.csv), [m3-entry-cross-root-20261003.tar.gz.008.csv](m3-entry-cross-root-20261003.tar.gz.008.csv), [m3-entry-cross-root-20261003.tar.gz.009.csv](m3-entry-cross-root-20261003.tar.gz.009.csv), [m3-entry-cross-root-20261003.tar.gz.010.csv](m3-entry-cross-root-20261003.tar.gz.010.csv), [m3-entry-cross-root-20261003.tar.gz.011.csv](m3-entry-cross-root-20261003.tar.gz.011.csv), [m3-entry-cross-root-20261003.tar.gz.012.csv](m3-entry-cross-root-20261003.tar.gz.012.csv), [m3-entry-cross-root-20261003.tar.gz.013.csv](m3-entry-cross-root-20261003.tar.gz.013.csv), [m3-entry-cross-root-20261003.tar.gz.014.csv](m3-entry-cross-root-20261003.tar.gz.014.csv), [m3-entry-cross-root-20261003.tar.gz.015.csv](m3-entry-cross-root-20261003.tar.gz.015.csv).
