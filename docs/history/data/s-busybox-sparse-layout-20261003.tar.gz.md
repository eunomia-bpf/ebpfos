# s-busybox-sparse-layout-20261003.tar.gz

Recorded 2026-10-10 from `results/s-busybox-sparse-layout-20261003.tar.gz`. Run date 2026-10-03 (name); lane S; stored allocation 172,077,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> Raw paired results, frozen source variants, objects, recipes, manifests and
> KVM serial output are under
> `results/s-busybox-sparse-layout-20261003/optimized/full/`. The replay recipe
> is `paired-shared.py`, using frozen `run-driver.py`; `paired-counts.json`
> and `newly-admitted.tsv` record the complete census. Each arm uses three
> real KVM guests with four vCPUs and 100/100/32 cases. All six guests reached
> `F_GUEST_END`, reported four CPUs and QEMU exit 0. After the completed
> census, the minimal image reports unsupported final `ioperm` and an init
> panic; the harness returns 1 because it expects a different debug-exit code.
> This is complete loader evidence, not successful guest shutdown or source
> body execution.

Recorded command/input/tool observations:

- `s-busybox-sparse-layout-20261003/control-shared/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `s-busybox-sparse-layout-20261003/control-shared/work/4516/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-sparse-layout-20261003/control-shared/work/4516/inline.bc -o /workspaces/repository/results/s-busybox-sparse-layout-20261003/control-shared/objects/4516.o
- `s-busybox-sparse-layout-20261003/control-shared/work/5887/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-sparse-layout-20261003/control-shared/work/5887/inline.bc -o /workspaces/repository/results/s-busybox-sparse-layout-20261003/control-shared/objects/5887.o

Observed results (source statements, including failed attempts):

- `s-busybox-sparse-layout-20261003/control-shared/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `s-busybox-sparse-layout-20261003/control-shared/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `s-busybox-sparse-layout-20261003/discarded-prototype.txt`: Initial selective-initialization prototype discarded without claiming its interrupted census: inferred accesses cannot justify leaving padding uninitialized before LLVM optimization. Candidate now retains every full unknown-map memcpy and relies only on ordinary LLVM optimization for dead-padding removal. The interrupted trial is not the retained paired result.
- `s-busybox-sparse-layout-20261003/aborted-before-plugin.txt`: Discarded initial compilation attempt: candidate plugin had not built (LLVM18 SROA requires an explicit options argument). No KVM result claimed.
- `s-busybox-sparse-layout-20261003/control-shared/guests/0/qemu-exit-code.txt`: 0
- `s-busybox-sparse-layout-20261003/optimized/pilot.log`: DONE candidate-shared compiled= 7 verified= 4
- `s-busybox-sparse-layout-20261003/pilot-fullcopy.log`: DONE control-shared compiled= 7 verified= 3
- `s-busybox-sparse-layout-20261003/pilot-fullcopy.log`: DONE candidate-shared compiled= 7 verified= 3

The extract contains 41,002 observation/field/table rows from 102 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 9,143 regular files and read 8,809 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- s-busybox-sparse-layout-20261003/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-sparse-layout-20261003/optimized/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-sparse-layout-20261003/optimized/full/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-sparse-layout-20261003/optimized/full/control-shared/guests/0/guest.log: 4456298 bytes of text not read
- s-busybox-sparse-layout-20261003/optimized/full/control-shared/guests/1/guest.log: 4329206 bytes of text not read
- s-busybox-sparse-layout-20261003/optimized/full/control-shared/guests/2/guest.log: 2859971 bytes of text not read
- s-busybox-sparse-layout-20261003/optimized/full/control-shared/work/14917/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-sparse-layout-20261003/optimized/full/control-shared/work/13668/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

13 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [s-busybox-sparse-layout-20261003.tar.gz.001.csv](s-busybox-sparse-layout-20261003.tar.gz.001.csv), [s-busybox-sparse-layout-20261003.tar.gz.002.csv](s-busybox-sparse-layout-20261003.tar.gz.002.csv), [s-busybox-sparse-layout-20261003.tar.gz.003.csv](s-busybox-sparse-layout-20261003.tar.gz.003.csv), [s-busybox-sparse-layout-20261003.tar.gz.004.csv](s-busybox-sparse-layout-20261003.tar.gz.004.csv), [s-busybox-sparse-layout-20261003.tar.gz.005.csv](s-busybox-sparse-layout-20261003.tar.gz.005.csv), [s-busybox-sparse-layout-20261003.tar.gz.006.csv](s-busybox-sparse-layout-20261003.tar.gz.006.csv).
