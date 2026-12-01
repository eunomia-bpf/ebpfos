# px1-sleep-restart-20261010a.tar.gz

Recorded 2026-10-10 from `results/px1-sleep-restart-20261010a.tar.gz`. Run date 2026-10-10 (name); workstream PX1; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/sleeping-call-restart/README.md](../../../experiments/proto/archive/native-abi/sleeping-call-restart/README.md):

> **What it teaches.** A blocking operation can publish effects before its
> wait. Entry replay alone loses its progress and changes Linux behavior.
> Progress transfer, a continuation or reversible pre-wait effects is needed
> for this case; BTF signatures cannot supply that information. Reader delay
> can keep the old call alive arbitrarily longer. These are real Linux pipe
> writes and thread joins; there is no kernel code unloading, actual runtime
> switch protocol or eBPF admission. A signal is the diagnostic interruption
> mechanism and its partial-return behavior is explicitly observed.
>
> **Raw.** `results/px1-sleep-restart-20261010a/`: compressed console/build logs,
> commands and summary.
>
> ```sh
> python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
>   --probe experiments/proto/archive/native-abi/sleeping-call-restart --native \
>   --out results/px1-sleep-restart-new
> ```

Recorded command/input/tool observations:

- `px1-sleep-restart-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-sleep-restart-20261010a/summary.txt`: PX1_SLEEP mode=0 first_queued=4096 old_return=8192 new_return=0 retire_ns=150719390 bytes=8192 duplicate=0 equal_native=1
- `px1-sleep-restart-20261010a/summary.txt`: PX1_SLEEP mode=1 first_queued=4096 old_return=4096 new_return=8192 retire_ns=228970 bytes=12288 duplicate=4096 equal_native=0
- `px1-sleep-restart-20261010a/summary.txt`: PX1_SLEEP mode=2 first_queued=4096 old_return=4096 new_return=4096 retire_ns=5775200 bytes=8192 duplicate=0 equal_native=1
- `px1-sleep-restart-20261010a/console.log.gz`: [    3.478982] probe (72) used greatest stack depth: 13688 bytes left
- `px1-sleep-restart-20261010a.tar.gz:artifact-counts`: regular_files=4
- `px1-sleep-restart-20261010a.tar.gz:artifact-counts`: member_bytes=10448

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-sleep-restart-20261010a.tar.gz.001.csv](px1-sleep-restart-20261010a.tar.gz.001.csv).
