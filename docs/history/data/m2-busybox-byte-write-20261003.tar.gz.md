# m2-busybox-byte-write-20261003.tar.gz

Recorded 2026-10-10 from `results/m2-busybox-byte-write-20261003.tar.gz`. Run date 2026-10-03 (name); lane M2; stored allocation 49,954,816 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/m2-busybox-set/byte-write-round.md](../../../experiments/m2-busybox-set/byte-write-round.md):

> Raw table, compiler logs, objects, and guest logs:
> `results/m2-busybox-byte-write-20261003/full/`. Disposable assembly and
> initramfs archives were removed. These are synthetic entry loads, not
> composed BusyBox execution or live replacement. Arena compat isolation is
> not verification.

From [experiments/m2-busybox-set/global-data-probe-round.md](../../../experiments/m2-busybox-set/global-data-probe-round.md):

> The complete **1,021 exact-name** set reused the same 163 BPF objects from
> `results/m2-busybox-byte-write-20261003/full/`. All 163 were reloaded on the
> same image (SHA-256 `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`)
> in two real four-vCPU KVM guests. Both reached `F_GUEST_END`; all 163 cases
> ended. The prior result was **163 compiled / 41 admitted**; this result is
> **163 compiled / 47 admitted**: **+0 compiled, +6 stock-verifier admissions**,
> with no admission regressions. The six new admissions are `fpstate_reset`,
> `calc_global_load`, `calc_global_load_tick`, `rcu_gpnum_ovf`,
> `workingset_activation`, and `count_mounts`. All previously passed objects
> still pass.

Recorded command/input/tool observations:

- `m2-busybox-byte-write-20261003/subset/work/11337/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-byte-write-20261003/subset/work/11337/abi.bc -o /workspaces/repository/results/m2-busybox-byte-write-20261003/subset/objects/11337.o
- `m2-busybox-byte-write-20261003/full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-byte-write-20261003/full/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-byte-write-20261003/full/work/3551/abi.bc -o /workspaces/repository/results/m2-busybox-byte-write-20261003/full/objects/3551.o
- `m2-busybox-byte-write-20261003/full/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-byte-write-20261003/full/work/6345/abi.bc -o /workspaces/repository/results/m2-busybox-byte-write-20261003/full/objects/6345.o
- `m2-busybox-byte-write-20261003/full/work/3162/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-byte-write-20261003/full/work/3162/abi.bc -o /workspaces/repository/results/m2-busybox-byte-write-20261003/full/objects/3162.o
- `m2-busybox-byte-write-20261003/full/work/14314/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-byte-write-20261003/full/work/14314/abi.bc -o /workspaces/repository/results/m2-busybox-byte-write-20261003/full/objects/14314.o
- `m2-busybox-byte-write-20261003/full/work/11507/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-byte-write-20261003/full/work/11507/abi.bc -o /workspaces/repository/results/m2-busybox-byte-write-20261003/full/objects/11507.o
- `m2-busybox-byte-write-20261003/full/work/3404/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-byte-write-20261003/full/work/3404/abi.bc -o /workspaces/repository/results/m2-busybox-byte-write-20261003/full/objects/3404.o

Observed results (source statements, including failed attempts):

- `m2-busybox-byte-write-20261003/subset/work/11337/codegen.log`: error: couldn't allocate output register for constraint 'q' at line 2156969068
- `m2-busybox-byte-write-20261003/subset/work/11337/codegen.log`: error: couldn't allocate output register for constraint 'q' at line 2156972961
- `m2-busybox-byte-write-20261003/subset/work/11337/codegen.log`: error: couldn't allocate input reg for constraint 'q' at line 2156982821
- `m2-busybox-byte-write-20261003/subset/work/11337/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m2-busybox-byte-write-20261003/subset/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `m2-busybox-byte-write-20261003/subset/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `m2-busybox-byte-write-20261003/subset/inventory/functions.tsv`: numeric.indirect_calls.count=20774
- `m2-busybox-byte-write-20261003/full/machine-table.tsv`: counts.kind.asm=572
- `m2-busybox-byte-write-20261003/full/machine-table.tsv`: counts.kind.intrinsic=2
- `m2-busybox-byte-write-20261003/full/machine-table.tsv`: counts.kind.module_asm=384
- `m2-busybox-byte-write-20261003/full/machine-table.tsv`: counts.call_kind.call=563
- `m2-busybox-byte-write-20261003/full/machine-table.tsv`: counts.call_kind.callbr=11
- `m2-busybox-byte-write-20261003/full/machine-table.tsv`: counts.call_kind.module=384

The extract contains 65,637 observation/field/table rows from 77 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,544 regular files and read 3,150 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m2-busybox-byte-write-20261003/subset/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-byte-write-20261003/subset/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-byte-write-20261003/subset/work/11337/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-byte-write-20261003/subset/patterns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-byte-write-20261003/full/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-byte-write-20261003/full/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-byte-write-20261003/full/guests/0/guest.log: 3595829 bytes of text not read
- m2-busybox-byte-write-20261003/full/work/12813/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

66 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [m2-busybox-byte-write-20261003.tar.gz.001.csv](m2-busybox-byte-write-20261003.tar.gz.001.csv), [m2-busybox-byte-write-20261003.tar.gz.002.csv](m2-busybox-byte-write-20261003.tar.gz.002.csv), [m2-busybox-byte-write-20261003.tar.gz.003.csv](m2-busybox-byte-write-20261003.tar.gz.003.csv), [m2-busybox-byte-write-20261003.tar.gz.004.csv](m2-busybox-byte-write-20261003.tar.gz.004.csv), [m2-busybox-byte-write-20261003.tar.gz.005.csv](m2-busybox-byte-write-20261003.tar.gz.005.csv), [m2-busybox-byte-write-20261003.tar.gz.006.csv](m2-busybox-byte-write-20261003.tar.gz.006.csv), [m2-busybox-byte-write-20261003.tar.gz.007.csv](m2-busybox-byte-write-20261003.tar.gz.007.csv), [m2-busybox-byte-write-20261003.tar.gz.008.csv](m2-busybox-byte-write-20261003.tar.gz.008.csv).
