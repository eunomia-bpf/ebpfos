# r-busybox-root-main-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/r-busybox-root-main-20261002.tar.gz`. Run date 2026-10-02 (name); lane R; stored allocation 8,855,552 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/checked-bounded-root-main.md](../../../docs/history/runtime-before-end-state/checked-bounded-root-main.md):

> Raw coverage, compiler and verifier logs:
> `results/r-busybox-bounded-root-20261002/current/`. The paired 4-KiB
> output-only control is `results/r-busybox-output4k-control-20261002/current/`.
> The earlier 16-byte output-only round is
> `results/r-busybox-root-main-20261002/current/`. This measures
> synthetic-entry load admission, not live component execution or Linux object
> ownership. Arena compat state provides isolation, not verification.

From [docs/history/runtime-before-end-state/checked-output-root-main.md](../../../docs/history/runtime-before-end-state/checked-output-root-main.md):

> Raw coverage, inputs, guest verifier logs and objects:
> `results/r-busybox-root-main-20261002/current/`. Baseline:
> `results/m2-busybox-cycle-20261002/round-matching-20261002/current/`.
> The result is synthetic-entry load admission, not live component execution
> or Linux object ownership. Arena compat state provides isolation, not
> verification.

Recorded command/input/tool observations:

- `r-busybox-root-main-20261002/current/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `r-busybox-root-main-20261002/current/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `r-busybox-root-main-20261002/current/work/14314/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-root-main-20261002/current/work/14314/abi.bc -o /workspaces/repository/results/r-busybox-root-main-20261002/current/objects/14314.o
- `r-busybox-root-main-20261002/current/work/11507/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-root-main-20261002/current/work/11507/abi.bc -o /workspaces/repository/results/r-busybox-root-main-20261002/current/objects/11507.o
- `r-busybox-root-main-20261002/current/work/3404/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-root-main-20261002/current/work/3404/abi.bc -o /workspaces/repository/results/r-busybox-root-main-20261002/current/objects/3404.o
- `r-busybox-root-main-20261002/current/work/13298/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-root-main-20261002/current/work/13298/abi.bc -o /workspaces/repository/results/r-busybox-root-main-20261002/current/objects/13298.o
- `r-busybox-root-main-20261002/current/work/14531/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-root-main-20261002/current/work/14531/abi.bc -o /workspaces/repository/results/r-busybox-root-main-20261002/current/objects/14531.o
- `r-busybox-root-main-20261002/current/work/12130/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-root-main-20261002/current/work/12130/abi.bc -o /workspaces/repository/results/r-busybox-root-main-20261002/current/objects/12130.o

Observed results (source statements, including failed attempts):

- `r-busybox-root-main-20261002/current/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-busybox-root-main-20261002/current/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-busybox-root-main-20261002/current/guests/0/guest.log`: OPEN_FAIL -2
- `r-busybox-root-main-20261002/current/guests/0/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `r-busybox-root-main-20261002/current/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `r-busybox-root-main-20261002/current/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `r-busybox-root-main-20261002/current/inventory/functions.tsv`: numeric.indirect_calls.count=20774
- `r-busybox-root-main-20261002/current/guests/0/qemu-exit-code.txt`: 0
- `r-busybox-root-main-20261002/current/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `r-busybox-root-main-20261002/current/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `r-busybox-root-main-20261002/current/coverage.tsv`: counts.first_failure.verifier_func_info=10
- `r-busybox-root-main-20261002/current/coverage.tsv`: counts.first_failure.verifier_line_info=6
- `r-busybox-root-main-20261002/current/coverage.tsv`: counts.first_failure.bpf_call_abi=2
- `r-busybox-root-main-20261002/current/coverage.tsv`: numeric.internal_calls.count=1021
- `r-busybox-root-main-20261002/current/coverage.tsv`: numeric.donor_calls.count=1021
- `r-busybox-root-main-20261002/current/coverage.tsv`: numeric.indirect_calls.count=1021

The extract contains 2,098 observation/field/table rows from 32 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,559 regular files and read 1,516 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- r-busybox-root-main-20261002/current/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-root-main-20261002/current/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-root-main-20261002/current/work/12130/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-root-main-20261002/current/work/11923/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-root-main-20261002/current/work/11647/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-root-main-20261002/current/work/18204/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-root-main-20261002/current/work/4763/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-busybox-root-main-20261002/current/work/3932/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

26 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [r-busybox-root-main-20261002.tar.gz.key-001.csv](r-busybox-root-main-20261002.tar.gz.key-001.csv).
