# p-percpu-index-20261003.tar.gz

Recorded 2026-10-10 from `results/p-percpu-index-20261003.tar.gz`. Run date 2026-10-03 (name); lane P; stored allocation 154,877,952 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-planner/BUSYBOX-PERCPU-INDEX.md](../../../experiments/p-planner/BUSYBOX-PERCPU-INDEX.md):

> A paired, complete 993-function run used the same LLVM 18.1.3 linked IR and Linux 7.1.8 KVM image in both arms (image SHA-256 `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`). The frozen control uses machine imports at `c0ee2314`; the candidate adds this rule. Both arms use the same P KOperation pass, ABI pass, entry-root pass, closure, and synthetic `syscall` load probe. Raw inputs, per-function coverage, verifier logs and QEMU exit codes: `results/p-percpu-index-20261003/full/`. All six guest batches reached `F_GUEST_END` with QEMU exit code 0.

Recorded command/input/tool observations:

- `p-percpu-index-20261003/pilot/control-shared/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `p-percpu-index-20261003/pilot/control-shared/work/4501/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-percpu-index-20261003/pilot/control-shared/work/4501/abi.bc -o /workspaces/repository/results/p-percpu-index-20261003/pilot/control-shared/objects/4501.o
- `p-percpu-index-20261003/pilot/control-shared/work/4499/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-percpu-index-20261003/pilot/control-shared/work/4499/abi.bc -o /workspaces/repository/results/p-percpu-index-20261003/pilot/control-shared/objects/4499.o
- `p-percpu-index-20261003/pilot/control-shared/work/4748/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-percpu-index-20261003/pilot/control-shared/work/4748/abi.bc -o /workspaces/repository/results/p-percpu-index-20261003/pilot/control-shared/objects/4748.o
- `p-percpu-index-20261003/pilot/candidate-shared/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `p-percpu-index-20261003/pilot/candidate-shared/work/4501/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-percpu-index-20261003/pilot/candidate-shared/work/4501/abi.bc -o /workspaces/repository/results/p-percpu-index-20261003/pilot/candidate-shared/objects/4501.o
- `p-percpu-index-20261003/pilot/candidate-shared/work/4499/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-percpu-index-20261003/pilot/candidate-shared/work/4499/abi.bc -o /workspaces/repository/results/p-percpu-index-20261003/pilot/candidate-shared/objects/4499.o
- `p-percpu-index-20261003/pilot/candidate-shared/work/4748/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-percpu-index-20261003/pilot/candidate-shared/work/4748/abi.bc -o /workspaces/repository/results/p-percpu-index-20261003/pilot/candidate-shared/objects/4748.o

Observed results (source statements, including failed attempts):

- `p-percpu-index-20261003/pilot/control-shared/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-percpu-index-20261003/pilot/control-shared/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-percpu-index-20261003/pilot/control-shared/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `p-percpu-index-20261003/pilot/control-shared/guests/0/guest.log`: math between map_value pointer and register with unbounded min value is not allowed
- `p-percpu-index-20261003/pilot/control-shared/guests/0/qemu-exit-code.txt`: 0
- `p-percpu-index-20261003/pilot/control-shared/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `p-percpu-index-20261003/pilot/control-shared/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `p-percpu-index-20261003/full/candidate-shared/coverage.tsv`: counts.first_failure.verifier_timeout=1
- `p-percpu-index-20261003/full/candidate-shared/coverage.tsv`: numeric.internal_calls.count=993
- `p-percpu-index-20261003/full/candidate-shared/coverage.tsv`: numeric.donor_calls.count=993
- `p-percpu-index-20261003/full/candidate-shared/coverage.tsv`: numeric.indirect_calls.count=993
- `p-percpu-index-20261003/full/paired.log`: DONE control-shared compiled= 233 verified= 76
- `p-percpu-index-20261003/full/paired.log`: DONE candidate-shared compiled= 233 verified= 77

The extract contains 150,737 observation/field/table rows from 88 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 9,315 regular files and read 8,265 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-percpu-index-20261003/full/control-shared/guests/1/guest.log: 5558946 bytes of text not read
- p-percpu-index-20261003/full/control-shared/guests/2/guest.log: 2924628 bytes of text not read
- p-percpu-index-20261003/full/control-shared/work/12983/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-percpu-index-20261003/full/control-shared/work/11949/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-percpu-index-20261003/full/control-shared/work/4466/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-percpu-index-20261003/full/control-shared/work/6430/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-percpu-index-20261003/full/control-shared/work/11952/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-percpu-index-20261003/full/control-shared/work/4763/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

76 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [p-percpu-index-20261003.tar.gz.001.csv](p-percpu-index-20261003.tar.gz.001.csv), [p-percpu-index-20261003.tar.gz.002.csv](p-percpu-index-20261003.tar.gz.002.csv), [p-percpu-index-20261003.tar.gz.003.csv](p-percpu-index-20261003.tar.gz.003.csv), [p-percpu-index-20261003.tar.gz.004.csv](p-percpu-index-20261003.tar.gz.004.csv), [p-percpu-index-20261003.tar.gz.005.csv](p-percpu-index-20261003.tar.gz.005.csv), [p-percpu-index-20261003.tar.gz.006.csv](p-percpu-index-20261003.tar.gz.006.csv), [p-percpu-index-20261003.tar.gz.007.csv](p-percpu-index-20261003.tar.gz.007.csv), [p-percpu-index-20261003.tar.gz.008.csv](p-percpu-index-20261003.tar.gz.008.csv), [p-percpu-index-20261003.tar.gz.009.csv](p-percpu-index-20261003.tar.gz.009.csv), [p-percpu-index-20261003.tar.gz.010.csv](p-percpu-index-20261003.tar.gz.010.csv), [p-percpu-index-20261003.tar.gz.011.csv](p-percpu-index-20261003.tar.gz.011.csv), [p-percpu-index-20261003.tar.gz.012.csv](p-percpu-index-20261003.tar.gz.012.csv), [p-percpu-index-20261003.tar.gz.013.csv](p-percpu-index-20261003.tar.gz.013.csv), [p-percpu-index-20261003.tar.gz.014.csv](p-percpu-index-20261003.tar.gz.014.csv), [p-percpu-index-20261003.tar.gz.015.csv](p-percpu-index-20261003.tar.gz.015.csv), [p-percpu-index-20261003.tar.gz.016.csv](p-percpu-index-20261003.tar.gz.016.csv), [p-percpu-index-20261003.tar.gz.017.csv](p-percpu-index-20261003.tar.gz.017.csv), [p-percpu-index-20261003.tar.gz.018.csv](p-percpu-index-20261003.tar.gz.018.csv).
