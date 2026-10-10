# proto-code-quality-20261010.tar.gz

Recorded 2026-10-10 from `results/proto-code-quality-20261010.tar.gz`. Run date 2026-10-10 (name); lane PROTO; stored allocation 143,360 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/code-quality/README.md](../../../experiments/proto/code-quality/README.md):

> Raw: `results/proto-code-quality-20261010/`: `availability.json.gz`,
> `timing-summary.txt.gz` (all 31 raw samples), `kvm/timing.tar.gz`, compressed
> serial/build logs, and the small extracted `source.bc.gz`. Failed attempts and
> earlier timing runs are separately named subdirectories. No canonical inputs
> were copied. Reproduce:

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-code-quality-20261010/availability.json.gz`: [0].failed_subprogram=strim
- `proto-code-quality-20261010/availability.json.gz`: [0].own_body_evidence.verdict=rejected
- `proto-code-quality-20261010/timing-summary.txt.gz`: sample 0 tsc_empty=44 tsc_syscall=4774 tsc_native=16940 tsc_bpf=36608 cycles_empty=17468 cycles_syscall=22172 cycles_native=39810 cycles_bpf=69987
- `proto-code-quality-20261010/timing-summary.txt.gz`: sample 1 tsc_empty=44 tsc_syscall=440 tsc_native=16544 tsc_bpf=36278 cycles_empty=14403 cycles_syscall=15564 cycles_native=39148 cycles_bpf=70210
- `proto-code-quality-20261010/timing-summary.txt.gz`: sample 2 tsc_empty=44 tsc_syscall=440 tsc_native=16522 tsc_bpf=36256 cycles_empty=14373 cycles_syscall=15337 cycles_native=39105 cycles_bpf=68856
- `proto-code-quality-20261010/first-timing/timing-summary.txt.gz`: sample 28 base=484 native=16632 bpf=32736
- `proto-code-quality-20261010/first-timing/timing-summary.txt.gz`: sample 29 base=748 native=17930 bpf=47366
- `proto-code-quality-20261010/first-timing/timing-summary.txt.gz`: sample 30 base=5852 native=20526 bpf=52470

The extract contains 1,560 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 30 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [proto-code-quality-20261010.tar.gz.001.csv](proto-code-quality-20261010.tar.gz.001.csv).
