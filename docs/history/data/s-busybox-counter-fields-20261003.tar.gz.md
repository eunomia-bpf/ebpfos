# s-busybox-counter-fields-20261003.tar.gz

Recorded 2026-10-10 from `results/s-busybox-counter-fields-20261003.tar.gz`. Run date 2026-10-03 (name); lane S; stored allocation 225,030,144 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> Both arms reuse the 724 unchanged preflight stops, regenerate all 269 roots
> that cleared preflight, and load every emitted BPF object afresh in real
> four-vCPU KVM (`-enable-kvm -cpu host -smp 4`). Raw sources, recipe,
> compilation logs, coverage, objects and guest logs are under
> `results/s-busybox-counter-fields-20261003/`:

Recorded command/input/tool observations:

- `s-busybox-counter-fields-20261003/candidate-full/guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `s-busybox-counter-fields-20261003/candidate-full/work/10615/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-counter-fields-20261003/candidate-full/work/10615/abi.bc -o /workspaces/repository/results/s-busybox-counter-fields-20261003/candidate-full/objects/10615.o
- `s-busybox-counter-fields-20261003/candidate-full/work/10638/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-counter-fields-20261003/candidate-full/work/10638/abi.bc -o /workspaces/repository/results/s-busybox-counter-fields-20261003/candidate-full/objects/10638.o

Observed results (source statements, including failed attempts):

- `s-busybox-counter-fields-20261003/candidate-full/coverage-original-parser.tsv`: counts.first_failure.unmapped_x86_operation=724
- `s-busybox-counter-fields-20261003/candidate-full/coverage-original-parser.tsv`: counts.first_failure.unresolved_external_btf=59
- `s-busybox-counter-fields-20261003/candidate-full/coverage-original-parser.tsv`: counts.first_failure.verifier_pointer_type=26
- `s-busybox-counter-fields-20261003/pilot2.log`: DONE candidate-pilot2 compiled= 0 verified= 0
- `s-busybox-counter-fields-20261003/pilot3.log`: DONE candidate-pilot3 compiled= 6 verified= 0
- `s-busybox-counter-fields-20261003/regression.log`: PASS: named and runtime-loaded counters retain base/field addresses; unknown bases and mismatched operands remain unchanged

The extract contains 78,411 observation/field/table rows from 202 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8,371 regular files and read 7,870 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- s-busybox-counter-fields-20261003/candidate-full/guests/0/guest.log: 3781558 bytes of text not read
- s-busybox-counter-fields-20261003/candidate-full/guests/1/guest.log: 2348365 bytes of text not read
- s-busybox-counter-fields-20261003/candidate-full/work/11949/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-counter-fields-20261003/candidate-full/work/13668/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-counter-fields-20261003/candidate-full/work/14003/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-counter-fields-20261003/candidate-full/work/14917/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-counter-fields-20261003/candidate-full/work/18230/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-counter-fields-20261003/candidate-full/work/4763/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

19 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [s-busybox-counter-fields-20261003.tar.gz.001.csv](s-busybox-counter-fields-20261003.tar.gz.001.csv), [s-busybox-counter-fields-20261003.tar.gz.002.csv](s-busybox-counter-fields-20261003.tar.gz.002.csv), [s-busybox-counter-fields-20261003.tar.gz.003.csv](s-busybox-counter-fields-20261003.tar.gz.003.csv), [s-busybox-counter-fields-20261003.tar.gz.004.csv](s-busybox-counter-fields-20261003.tar.gz.004.csv), [s-busybox-counter-fields-20261003.tar.gz.005.csv](s-busybox-counter-fields-20261003.tar.gz.005.csv), [s-busybox-counter-fields-20261003.tar.gz.006.csv](s-busybox-counter-fields-20261003.tar.gz.006.csv), [s-busybox-counter-fields-20261003.tar.gz.007.csv](s-busybox-counter-fields-20261003.tar.gz.007.csv), [s-busybox-counter-fields-20261003.tar.gz.008.csv](s-busybox-counter-fields-20261003.tar.gz.008.csv), [s-busybox-counter-fields-20261003.tar.gz.009.csv](s-busybox-counter-fields-20261003.tar.gz.009.csv), [s-busybox-counter-fields-20261003.tar.gz.010.csv](s-busybox-counter-fields-20261003.tar.gz.010.csv).
