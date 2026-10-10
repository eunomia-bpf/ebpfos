# r-busybox-roots-20261002.tar.gz

Recorded 2026-10-10 from `results/r-busybox-roots-20261002.tar.gz`. Run date 2026-10-02 (name); lane R; stored allocation 23,941,120 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/busybox-root-map-linkage.md](../../../docs/history/runtime-before-end-state/busybox-root-map-linkage.md):

> Only `do_output_char` and `__uart_start` changed from libbpf open failure to
> admission. No compiled object or admission was lost. Both arms completed two
> real four-vCPU KVM guest batches with `F_GUEST_END`. They use the same
> Clang/LLVM 18.1.3 linked IR, image SHA-256
> `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`,
> pass revision `2ede571f`, exact form table, KOperation IDs, and root rule.
> Raw: `results/r-busybox-roots-20261002/{paired-baseline,map-linkage-full}/`.

From [docs/history/runtime-before-end-state/busybox-root-range.md](../../../docs/history/runtime-before-end-state/busybox-root-range.md):

> `chacha_block_generic` is the sole gained admission; no compiled object or
> admission was lost. Both runs used the same Clang/LLVM 18.1.3 linked IR,
> matching image SHA-256
> `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`,
> pass revision `2ede571f`, form table, KOperation IDs and 4-KiB checked-root
> mode. The new pass source is the tested tree object in candidate revision
> `ff3e97d59bddabe403dc86d65d11081d96bdff03`. Raw coverage and two
> four-vCPU guest logs: `results/r-busybox-root-range-20261002/full/`.
> Previous control: `results/r-busybox-roots-20261002/map-linkage-full/`.
> The guest logs end in `F_GUEST_END` and show `LOAD_RESULT 0` for the gained
> function.

Recorded command/input/tool observations:

- `r-busybox-roots-20261002/map-linkage-subset/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `r-busybox-roots-20261002/map-linkage-subset/work/17494/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-roots-20261002/map-linkage-subset/work/17494/callbacks.bc -o /workspaces/repository/results/r-busybox-roots-20261002/map-linkage-subset/objects/17494.o
- `r-busybox-roots-20261002/map-linkage-subset/work/17950/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-roots-20261002/map-linkage-subset/work/17950/callbacks.bc -o /workspaces/repository/results/r-busybox-roots-20261002/map-linkage-subset/objects/17950.o
- `r-busybox-roots-20261002/paired-baseline/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `r-busybox-roots-20261002/paired-baseline/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `r-busybox-roots-20261002/paired-baseline/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-roots-20261002/paired-baseline/work/6345/abi.bc -o /workspaces/repository/results/r-busybox-roots-20261002/paired-baseline/objects/6345.o
- `r-busybox-roots-20261002/paired-baseline/work/14314/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-roots-20261002/paired-baseline/work/14314/abi.bc -o /workspaces/repository/results/r-busybox-roots-20261002/paired-baseline/objects/14314.o
- `r-busybox-roots-20261002/paired-baseline/work/11507/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-roots-20261002/paired-baseline/work/11507/abi.bc -o /workspaces/repository/results/r-busybox-roots-20261002/paired-baseline/objects/11507.o

Observed results (source statements, including failed attempts):

- `r-busybox-roots-20261002/map-linkage-subset/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-busybox-roots-20261002/map-linkage-subset/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-busybox-roots-20261002/map-linkage-subset/work/17494/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `r-busybox-roots-20261002/map-linkage-subset/work/17950/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `r-busybox-roots-20261002/map-linkage-subset/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `r-busybox-roots-20261002/map-linkage-subset/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `r-busybox-roots-20261002/map-linkage-subset/inventory/functions.tsv`: numeric.indirect_calls.count=20774
- `r-busybox-roots-20261002/map-linkage-subset/guests/0/qemu-exit-code.txt`: 0
- `r-busybox-roots-20261002/map-linkage-subset/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `r-busybox-roots-20261002/map-linkage-subset/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `r-busybox-roots-20261002/map-linkage-full/machine-table.tsv`: counts.kind.asm=572
- `r-busybox-roots-20261002/map-linkage-full/machine-table.tsv`: counts.kind.intrinsic=2
- `r-busybox-roots-20261002/map-linkage-full/machine-table.tsv`: counts.kind.module_asm=384
- `r-busybox-roots-20261002/map-linkage-full/machine-table.tsv`: counts.call_kind.call=563
- `r-busybox-roots-20261002/map-linkage-full/machine-table.tsv`: counts.call_kind.callbr=11
- `r-busybox-roots-20261002/map-linkage-full/machine-table.tsv`: counts.call_kind.module=384

The extract contains 109,754 observation/field/table rows from 63 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,922 regular files and read 3,798 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- r-busybox-roots-20261002/map-linkage-subset/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-roots-20261002/map-linkage-subset/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-roots-20261002/map-linkage-subset/patterns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-roots-20261002/paired-baseline/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-roots-20261002/paired-baseline/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-roots-20261002/paired-baseline/work/11923/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-roots-20261002/paired-baseline/work/18204/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-roots-20261002/paired-baseline/work/4763/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

43 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [r-busybox-roots-20261002.tar.gz.001.csv](r-busybox-roots-20261002.tar.gz.001.csv), [r-busybox-roots-20261002.tar.gz.002.csv](r-busybox-roots-20261002.tar.gz.002.csv), [r-busybox-roots-20261002.tar.gz.003.csv](r-busybox-roots-20261002.tar.gz.003.csv), [r-busybox-roots-20261002.tar.gz.004.csv](r-busybox-roots-20261002.tar.gz.004.csv), [r-busybox-roots-20261002.tar.gz.005.csv](r-busybox-roots-20261002.tar.gz.005.csv), [r-busybox-roots-20261002.tar.gz.006.csv](r-busybox-roots-20261002.tar.gz.006.csv), [r-busybox-roots-20261002.tar.gz.007.csv](r-busybox-roots-20261002.tar.gz.007.csv), [r-busybox-roots-20261002.tar.gz.008.csv](r-busybox-roots-20261002.tar.gz.008.csv), [r-busybox-roots-20261002.tar.gz.009.csv](r-busybox-roots-20261002.tar.gz.009.csv), [r-busybox-roots-20261002.tar.gz.010.csv](r-busybox-roots-20261002.tar.gz.010.csv), [r-busybox-roots-20261002.tar.gz.011.csv](r-busybox-roots-20261002.tar.gz.011.csv), [r-busybox-roots-20261002.tar.gz.012.csv](r-busybox-roots-20261002.tar.gz.012.csv), [r-busybox-roots-20261002.tar.gz.013.csv](r-busybox-roots-20261002.tar.gz.013.csv).
