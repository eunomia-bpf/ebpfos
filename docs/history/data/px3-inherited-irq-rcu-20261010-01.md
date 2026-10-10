# px3-inherited-irq-rcu-20261010-01

Recorded 2026-10-10 from `results/px3-inherited-irq-rcu-20261010-01`. Run date 2026-10-10 (name); lane PX3; stored allocation 36,864 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/inherited-irq-rcu/README.md](../../../experiments/proto/inherited-irq-rcu/README.md):

> Raw compressed build/disassembly, console, seven verifier logs, summary and commands.
> Runner checks archive/negative diagnostics. No canonical IR/BTF/image copies;
> temporary builds removed; verifier unchanged.
> Full record and reproduction options.
> Inherited-protection lesson.
> Preservation audit.

Recorded command/input/tool observations:

- `px3-inherited-irq-rcu-20261010-01/linux-console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-inherited-irq-rcu-20261010-01/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `px3-inherited-irq-rcu-20261010-01/linux-console.log.gz`: libbpf: prog 'component': BPF program load failed: -EINVAL
- `px3-inherited-irq-rcu-20261010-01/linux-console.log.gz`: libbpf: prog 'component': failed to load: -EINVAL
- `px3-inherited-irq-rcu-20261010-01/linux-console.log.gz`: PX3_INHERITED_ADMIT name=bare admitted=1 error=0 expected=1
- `px3-inherited-irq-rcu-20261010-01/linux-console.log.gz`: PX3_INHERITED_ADMIT name=irq_pair admitted=1 error=0 expected=1
- `px3-inherited-irq-rcu-20261010-01/linux-console.log.gz`: PX3_INHERITED_ADMIT name=rcu_pair admitted=1 error=0 expected=1
- `px3-inherited-irq-rcu-20261010-01/summary.json`: records[9].admitted=0
- `px3-inherited-irq-rcu-20261010-01/summary.json`: records[9].error=-22
- `px3-inherited-irq-rcu-20261010-01/summary.json`: records[16].failures=0

The extract contains 580 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [px3-inherited-irq-rcu-20261010-01.001.csv](px3-inherited-irq-rcu-20261010-01.001.csv).
