# p-pushf-component-20261006.tar.gz

Recorded 2026-10-10 from `results/p-pushf-component-20261006.tar.gz`. Run date 2026-10-06 (name); lane P; stored allocation 11,206,656 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-planner/PUSHF-COMPONENT.md](../../../experiments/p-planner/PUSHF-COMPONENT.md):

> Native images/ELF/map/config are retained outside results under
> `/workspaces/canonical/20261006-e8e943776/p-pushf-{control,candidate}/`.
> Raw evidence:`results/p-pushf-component-20261006.tar.gz`, including both
> completed guest transcripts, all failed harness attempts, build commands,
> registration patch and measurement-block/lock reports. No large IR or image
> is stored in that archive. Arena compat isolates; it is not verification.

Recorded command/input/tool observations:

- `p-pushf-component-20261006/no-net-fixture-probe/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #12 SMP PREEMPT Tue Oct  6 18:27:18 UTC 2026
- `p-pushf-component-20261006/unpatched-probe/guest.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #11 SMP PREEMPT Tue Oct  6 18:19:30 UTC 2026
- `p-pushf-component-20261006/initial-control-probe/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT Tue Oct  6 16:00:53 UTC 2026

Observed results (source statements, including failed attempts):

- `p-pushf-component-20261006/no-net-fixture-probe/guest.log`: calling kernel function bpf_ebpfos_x86_pushf64 is not allowed
- `p-pushf-component-20261006/no-net-fixture-probe/guest.log`: PUSHF64_COMPONENT_RESULT=FAIL
- `p-pushf-component-20261006/no-net-fixture-probe/qemu-exit-code.txt`: 0
- `p-pushf-component-20261006/no-net-fixture-probe/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-pushf-component-20261006/no-net-fixture-probe/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-pushf-component-20261006/control/metadata/native-functions.txt`: trace_raw_output_percpu_alloc_percpu_fail
- `p-pushf-component-20261006/control/metadata/native-functions.txt`: tracefs_failed_creating
- `p-pushf-component-20261006/control/metadata/native-functions.txt`: tty_ldisc_failto

The extract contains 11,065 observation/field/table rows from 23 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 93 regular files and read 60 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- p-pushf-component-20261006/candidate-native-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-pushf-component-20261006/unpatched-metadata/native-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-pushf-component-20261006/candidate/metadata/native-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-pushf-component-20261006/control/metadata/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-pushf-component-20261006/control/metadata/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-pushf-component-20261006/control/metadata/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-pushf-component-20261006/control/metadata/native-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-pushf-component-20261006.tar.gz.001.csv](p-pushf-component-20261006.tar.gz.001.csv), [p-pushf-component-20261006.tar.gz.002.csv](p-pushf-component-20261006.tar.gz.002.csv).
