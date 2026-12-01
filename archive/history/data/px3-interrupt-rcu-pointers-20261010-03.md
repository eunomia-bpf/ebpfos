# px3-interrupt-rcu-pointers-20261010-03

Recorded 2026-10-10 from `results/px3-interrupt-rcu-pointers-20261010-03`. Run date 2026-10-10 (name); workstream PX3; stored allocation 225,280 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/interrupt-rcu-pointers/README.md](../../../experiments/proto/archive/native-abi/interrupt-rcu-pointers/README.md):

> **Identity and raw path.** Guest Linux
> `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`, built October 3
> at 23:25:12 UTC with GCC 13.3.0/GNU ld 2.42; native module GCC 13.3.0.
> The running image's existing verifier/JIT and sysfs-mounted BTF are used
> in place. No verifier rule, budget or product path changes.
> Passing evidence: run 03, with
> compressed console, verifier/kernel logs, component objects, exported
> bytecode and exact JIT bytes, plus `summary.json` and the KVM command.
> Run `01` retains an unavailable `bpf_task_acquire` call; run `02` retains
> all 12,288 delivered calls with the mistaken caller-equals-entry depth oracle.
> The public bytecode dump normalizes probe-load modes, so it cannot by itself
> identify exception handling.

Recorded command/input/tool observations:

- `px3-interrupt-rcu-pointers-20261010-03/linux-console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-interrupt-rcu-pointers-20261010-03/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `px3-interrupt-rcu-pointers-20261010-03/linux-console.log.gz`: libbpf: prog 'component': BPF program load failed: -EACCES
- `px3-interrupt-rcu-pointers-20261010-03/linux-console.log.gz`: libbpf: prog 'component': failed to load: -EACCES
- `px3-interrupt-rcu-pointers-20261010-03/linux-console.log.gz`: PX3_RCU_ADMIT name=implicit error=0 expected=1
- `px3-interrupt-rcu-pointers-20261010-03/linux-console.log.gz`: PX3_RCU_ADMIT name=local error=0 expected=1
- `px3-interrupt-rcu-pointers-20261010-03/linux-console.log.gz`: PX3_RCU_ADMIT name=borrowed_read error=0 expected=1
- `px3-interrupt-rcu-pointers-20261010-03/summary.json`: records[43].failures=0
- `px3-interrupt-rcu-pointers-20261010-03:artifact-counts`: regular_files=20
- `px3-interrupt-rcu-pointers-20261010-03:artifact-counts`: member_bytes=163057

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 20 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px3-interrupt-rcu-pointers-20261010-03.001.csv](px3-interrupt-rcu-pointers-20261010-03.001.csv).
