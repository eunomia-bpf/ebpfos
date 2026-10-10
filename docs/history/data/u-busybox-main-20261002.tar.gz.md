# u-busybox-main-20261002.tar.gz

Recorded 2026-10-10 from `results/u-busybox-main-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 174,211,072 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/BUSYBOX-MACHINE.md](../../../experiments/u-imports/BUSYBOX-MACHINE.md):

> Raw trace, exact joins, compiler rows, paired guest logs and input identities:
> `results/u-busybox-main-20261002/`. Control and candidate source snapshots
> are `d071be515afa6cc963bbc02dc9cded65837eb41a` and
> `018205a929a0d0d2413f8ee9538f095b81454e91`; the latter changes only
> the machine pass's BTF declaration metadata from the former, and the control
> does not enable that pass. The final committed pass sources match these
> snapshots. Both guest arms report four CPUs and `F_GUEST_END`.

Recorded command/input/tool observations:

- `u-busybox-main-20261002/ktime_get.codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-busybox-main-20261002/ktime_get.p.bc -o results/u-busybox-main-20261002/ktime_get.o
- `u-busybox-main-20261002/candidate-btf/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Fri Oct  2 21:07:47 UTC 2026
- `u-busybox-main-20261002/candidate-btf/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Fri Oct  2 21:07:47 UTC 2026
- `u-busybox-main-20261002/candidate-btf/work/11659/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-main-20261002/candidate-btf/work/11659/abi.bc -o /workspaces/repository/results/u-busybox-main-20261002/candidate-btf/objects/11659.o
- `u-busybox-main-20261002/candidate-btf/work/12227/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-main-20261002/candidate-btf/work/12227/abi.bc -o /workspaces/repository/results/u-busybox-main-20261002/candidate-btf/objects/12227.o
- `u-busybox-main-20261002/candidate-btf/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-main-20261002/candidate-btf/work/6345/abi.bc -o /workspaces/repository/results/u-busybox-main-20261002/candidate-btf/objects/6345.o
- `u-busybox-main-20261002/candidate-btf/work/11525/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-main-20261002/candidate-btf/work/11525/abi.bc -o /workspaces/repository/results/u-busybox-main-20261002/candidate-btf/objects/11525.o
- `u-busybox-main-20261002/candidate-btf/work/11526/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-main-20261002/candidate-btf/work/11526/abi.bc -o /workspaces/repository/results/u-busybox-main-20261002/candidate-btf/objects/11526.o

Observed results (source statements, including failed attempts):

- `u-busybox-main-20261002/ktime_get.codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `u-busybox-main-20261002/candidate-btf/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-busybox-main-20261002/candidate-btf/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-busybox-main-20261002/candidate-btf/guests/0/guest.log`: OPEN_FAIL -2
- `u-busybox-main-20261002/inventory/functions.tsv`: numeric.internal_calls.count=20779
- `u-busybox-main-20261002/inventory/functions.tsv`: numeric.donor_calls.count=20779
- `u-busybox-main-20261002/inventory/functions.tsv`: numeric.indirect_calls.count=20779
- `u-busybox-main-20261002/ktime_get.codegen.log`: 1.	Running pass 'Function Pass Manager' on module 'results/u-busybox-main-20261002/ktime_get.p.bc'.
- `u-busybox-main-20261002/ktime_get.codegen.log`: 2.	Running pass 'BPF Assembly Printer' on function '@ktime_get'
- `u-busybox-main-20261002/generator/lowering-table.tsv`: counts.kind.intrinsic=2
- `u-busybox-main-20261002/generator/lowering-table.tsv`: counts.kind.module_asm=384
- `u-busybox-main-20261002/generator/lowering-table.tsv`: counts.call_kind.call=563
- `u-busybox-main-20261002/generator/lowering-table.tsv`: counts.call_kind.callbr=11
- `u-busybox-main-20261002/generator/lowering-table.tsv`: counts.call_kind.module=384
- `u-busybox-main-20261002/ktime_get.asm.log`: <inline asm>:1:2: error: invalid register/token name

The extract contains 239,604 observation/field/table rows from 90 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,501 regular files and read 2,768 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-busybox-main-20261002/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-main-20261002/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-main-20261002/candidate-btf/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-main-20261002/candidate-btf/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-main-20261002/candidate-btf/work/11659/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-main-20261002/candidate-btf/work/18209/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-main-20261002/candidate-btf/work/17499/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-main-20261002/candidate-btf/work/4763/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

73 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-busybox-main-20261002.tar.gz.001.csv](u-busybox-main-20261002.tar.gz.001.csv), [u-busybox-main-20261002.tar.gz.002.csv](u-busybox-main-20261002.tar.gz.002.csv), [u-busybox-main-20261002.tar.gz.003.csv](u-busybox-main-20261002.tar.gz.003.csv), [u-busybox-main-20261002.tar.gz.004.csv](u-busybox-main-20261002.tar.gz.004.csv), [u-busybox-main-20261002.tar.gz.005.csv](u-busybox-main-20261002.tar.gz.005.csv), [u-busybox-main-20261002.tar.gz.006.csv](u-busybox-main-20261002.tar.gz.006.csv), [u-busybox-main-20261002.tar.gz.007.csv](u-busybox-main-20261002.tar.gz.007.csv), [u-busybox-main-20261002.tar.gz.008.csv](u-busybox-main-20261002.tar.gz.008.csv), [u-busybox-main-20261002.tar.gz.009.csv](u-busybox-main-20261002.tar.gz.009.csv), [u-busybox-main-20261002.tar.gz.010.csv](u-busybox-main-20261002.tar.gz.010.csv), [u-busybox-main-20261002.tar.gz.011.csv](u-busybox-main-20261002.tar.gz.011.csv), [u-busybox-main-20261002.tar.gz.012.csv](u-busybox-main-20261002.tar.gz.012.csv), [u-busybox-main-20261002.tar.gz.013.csv](u-busybox-main-20261002.tar.gz.013.csv), [u-busybox-main-20261002.tar.gz.014.csv](u-busybox-main-20261002.tar.gz.014.csv), [u-busybox-main-20261002.tar.gz.015.csv](u-busybox-main-20261002.tar.gz.015.csv), [u-busybox-main-20261002.tar.gz.016.csv](u-busybox-main-20261002.tar.gz.016.csv), [u-busybox-main-20261002.tar.gz.017.csv](u-busybox-main-20261002.tar.gz.017.csv), [u-busybox-main-20261002.tar.gz.018.csv](u-busybox-main-20261002.tar.gz.018.csv), [u-busybox-main-20261002.tar.gz.019.csv](u-busybox-main-20261002.tar.gz.019.csv), [u-busybox-main-20261002.tar.gz.020.csv](u-busybox-main-20261002.tar.gz.020.csv), [u-busybox-main-20261002.tar.gz.021.csv](u-busybox-main-20261002.tar.gz.021.csv), [u-busybox-main-20261002.tar.gz.022.csv](u-busybox-main-20261002.tar.gz.022.csv), [u-busybox-main-20261002.tar.gz.023.csv](u-busybox-main-20261002.tar.gz.023.csv), [u-busybox-main-20261002.tar.gz.024.csv](u-busybox-main-20261002.tar.gz.024.csv), [u-busybox-main-20261002.tar.gz.025.csv](u-busybox-main-20261002.tar.gz.025.csv).
