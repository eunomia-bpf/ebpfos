# px3-interrupt-rcu-pointers-20261010-02

Recorded 2026-10-10 from `results/px3-interrupt-rcu-pointers-20261010-02`. Run date 2026-10-10 (name); lane PX3; stored allocation 172,032 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/lessons/raw-tracepoint-rcu-entry-depth.md](../../../docs/lessons/raw-tracepoint-rcu-entry-depth.md):

> The native caller's RCU nesting count was not the compiled callee's entry
> count in the
> interrupt pointer prototype.
> The first runtime oracle assumed equality. All 12,288 compiled calls arrived,
> but every one of the 24 context/level/program cells reported a depth error:
> the compiled entry count was exactly one greater than the native count.
> This failing oracle is retained in
> `results/px3-interrupt-rcu-pointers-20261010-02/`.

Recorded command/input/tool observations:

- `px3-interrupt-rcu-pointers-20261010-02/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-interrupt-rcu-pointers-20261010-02/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `px3-interrupt-rcu-pointers-20261010-02/linux-console.log.gz`: libbpf: prog 'component': BPF program load failed: -EACCES
- `px3-interrupt-rcu-pointers-20261010-02/linux-console.log.gz`: libbpf: prog 'component': failed to load: -EACCES
- `px3-interrupt-rcu-pointers-20261010-02/linux-console.log.gz`: PX3_RCU_ADMIT name=implicit error=0 expected=1
- `px3-interrupt-rcu-pointers-20261010-02/linux-console.log.gz`: PX3_RCU_ADMIT name=local error=0 expected=1
- `px3-interrupt-rcu-pointers-20261010-02/linux-console.log.gz`: PX3_RCU_ADMIT name=borrowed_read error=0 expected=1
- `px3-interrupt-rcu-pointers-20261010-02/linux-summary.txt.gz`: PX3_RCU_COMPILED name=reload kind=1 phase=2 calls=512 errors=512 before_min=3 before_max=3 inside_min=4 inside_max=4 after_min=3 after_max=3
- `px3-interrupt-rcu-pointers-20261010-02/linux-summary.txt.gz`: PX3_RCU_DONE calls=12288 failures=24 timeout=0
- `px3-interrupt-rcu-pointers-20261010-02/linux-summary.txt.gz`: PX3_EXIT=1

The extract contains 582 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 11 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [px3-interrupt-rcu-pointers-20261010-02.001.csv](px3-interrupt-rcu-pointers-20261010-02.001.csv).
