# s-busybox-pointer-select-20261003.tar.gz

Recorded 2026-10-10 from `results/s-busybox-pointer-select-20261003.tar.gz`. Run date 2026-10-03 (name); lane S; stored allocation 174,743,552 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> Raw evidence is `results/s-busybox-pointer-select-20261003/`, including
> `paired-counts.json`, both `*-shared/coverage.tsv`, `newly-admitted.tsv`,
> guest logs, load archives and the frozen replay recipe. The focused pair
> was **9/4 → 9/5**. The full pair freshly loads every object in six real
> four-vCPU KVM guests (`-enable-kvm -cpu host -smp 4`); all six record the
> complete case count and `F_GUEST_END`.

Recorded command/input/tool observations:

- `s-busybox-pointer-select-20261003/candidate-debug/work/12218/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-pointer-select-20261003/candidate-debug/work/12218/abi.bc -o /workspaces/repository/results/s-busybox-pointer-select-20261003/candidate-debug/objects/12218.o
- `s-busybox-pointer-select-20261003/candidate-pilot/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `s-busybox-pointer-select-20261003/candidate-pilot/work/11674/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-pointer-select-20261003/candidate-shared/work/11674/abi.bc -o /workspaces/repository/results/s-busybox-pointer-select-20261003/candidate-shared/objects/11674.o

Observed results (source statements, including failed attempts):

- `s-busybox-pointer-select-20261003/candidate-debug/work/12218/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `s-busybox-pointer-select-20261003/candidate-pilot/coverage.tsv`: counts.first_failure.verifier_invalid_access=1
- `s-busybox-pointer-select-20261003/candidate-debug/work/12218/codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/results/s-busybox-pointer-select-20261003/candidate-debug/work/12218/abi.bc'.
- `s-busybox-pointer-select-20261003/candidate-debug/work/12218/codegen.log`: 2.	Running pass 'BPF Assembly Printer' on function '@is_mergeable_anon_vma'
- `s-busybox-pointer-select-20261003/paired-counts.json`: newly_admitted[0]=is_mergeable_anon_vma
- `s-busybox-pointer-select-20261003/pilot.log`: DONE control-shared compiled= 9 verified= 4
- `s-busybox-pointer-select-20261003/pilot.log`: DONE candidate-shared compiled= 9 verified= 5

The extract contains 42,166 observation/field/table rows from 115 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8,419 regular files and read 7,890 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- s-busybox-pointer-select-20261003/candidate-shared/guests/0/guest.log: 3806497 bytes of text not read
- s-busybox-pointer-select-20261003/candidate-shared/guests/1/guest.log: 4180884 bytes of text not read
- s-busybox-pointer-select-20261003/candidate-shared/guests/2/guest.log: 2810918 bytes of text not read
- s-busybox-pointer-select-20261003/candidate-shared/work/11949/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-pointer-select-20261003/candidate-shared/work/13668/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-pointer-select-20261003/candidate-shared/work/14003/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-pointer-select-20261003/candidate-shared/work/14917/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-pointer-select-20261003/candidate-shared/work/18230/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

21 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [s-busybox-pointer-select-20261003.tar.gz.001.csv](s-busybox-pointer-select-20261003.tar.gz.001.csv), [s-busybox-pointer-select-20261003.tar.gz.002.csv](s-busybox-pointer-select-20261003.tar.gz.002.csv), [s-busybox-pointer-select-20261003.tar.gz.003.csv](s-busybox-pointer-select-20261003.tar.gz.003.csv), [s-busybox-pointer-select-20261003.tar.gz.004.csv](s-busybox-pointer-select-20261003.tar.gz.004.csv), [s-busybox-pointer-select-20261003.tar.gz.005.csv](s-busybox-pointer-select-20261003.tar.gz.005.csv).
