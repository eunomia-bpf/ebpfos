# u-busybox-add64-20261003.tar.gz

Recorded 2026-10-10 from `results/u-busybox-add64-20261003.tar.gz`. Run date 2026-10-03 (name); lane U; stored allocation 19,742,720 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/BUSYBOX-PERCPU-ADD64.md](../../../experiments/u-imports/BUSYBOX-PERCPU-ADD64.md):

> Raw coverage, BPF objects, compiler logs, and guest logs:
> `results/u-busybox-add64-20261003/full/`; paired control:
> `results/p-mb-20261003/candidate/`. Disposable assembly and guest image
> copies were removed. Synthetic-entry admission is not live compiled
> execution; arena compat isolation is not verification.

Recorded command/input/tool observations:

- `u-busybox-add64-20261003/full/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #7 SMP PREEMPT Fri Oct  2 23:20:43 UTC 2026
- `u-busybox-add64-20261003/full/guests/1/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #7 SMP PREEMPT Fri Oct  2 23:20:43 UTC 2026
- `u-busybox-add64-20261003/full/work/14327/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-add64-20261003/full/work/14327/abi.bc -o /workspaces/repository/results/u-busybox-add64-20261003/full/objects/14327.o

Observed results (source statements, including failed attempts):

- `u-busybox-add64-20261003/full/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-busybox-add64-20261003/full/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-busybox-add64-20261003/full/whole-forms.tsv`: counts.kind.module_asm=15456
- `u-busybox-add64-20261003/full/whole-forms.tsv`: counts.kind.asm=32504
- `u-busybox-add64-20261003/full/whole-forms.tsv`: counts.kind.intrinsic=4611
- `u-busybox-add64-20261003/candidate/machine-table.tsv`: counts.call_kind.call=563
- `u-busybox-add64-20261003/candidate/machine-table.tsv`: counts.call_kind.callbr=11
- `u-busybox-add64-20261003/candidate/machine-table.tsv`: counts.call_kind.module=384

The extract contains 29,353 observation/field/table rows from 62 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,231 regular files and read 2,062 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-busybox-add64-20261003/full/work/4763/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-add64-20261003/full/work/5477/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-add64-20261003/full/work/14904/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-add64-20261003/full/work/13655/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-add64-20261003/full/work/13990/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-add64-20261003/full/work/18217/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-add64-20261003/full/work/11936/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-busybox-add64-20261003.tar.gz.001.csv](u-busybox-add64-20261003.tar.gz.001.csv), [u-busybox-add64-20261003.tar.gz.002.csv](u-busybox-add64-20261003.tar.gz.002.csv), [u-busybox-add64-20261003.tar.gz.003.csv](u-busybox-add64-20261003.tar.gz.003.csv), [u-busybox-add64-20261003.tar.gz.004.csv](u-busybox-add64-20261003.tar.gz.004.csv).
