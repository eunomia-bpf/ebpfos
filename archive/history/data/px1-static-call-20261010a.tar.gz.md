# px1-static-call-20261010a.tar.gz

Recorded 2026-10-10 from `results/px1-static-call-20261010a.tar.gz`. Run date 2026-10-10 (name); workstream PX1; stored allocation 16,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/performance/native-static-call-cost/README.md](../../../experiments/proto/archive/performance/native-static-call-cost/README.md):

> **What it teaches.** Native patched binding can be close to a direct call
> on the ordinary path. Read-side accounting adds measurable work; selecting
> a direct target does not establish zero-cost retirement. Patching code has
> a very different publication cost from the first probe's pointer store.
> TSC ticks are not core cycles or nanoseconds. Measurements have host noise
> and do not establish a bound. No code version is individually unloaded
> during the load, and this stock native API is not an eBPF compiler/runtime
> implementation or admission result.
>
> **Raw.** `results/px1-static-call-20261010a/`: compressed console/build logs,
> compiler versions, commands, summary and `analysis.json` (every sample).
>
> ```sh
> python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
>   --probe experiments/proto/archive/performance/native-static-call-cost --out results/px1-static-call-new
> python3 experiments/proto/archive/performance/native-static-call-cost/analyze.py results/px1-static-call-new
> ```

Recorded command/input/tool observations:

- `px1-static-call-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px1-static-call-20261010a/compiler-versions.txt.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `px1-static-call-20261010a/summary.txt`: [    2.135348] PX1_CYCLES repeat=0 mode=0 calls=4096 tsc_ticks=35376
- `px1-static-call-20261010a/summary.txt`: [    2.138388] PX1_CYCLES repeat=0 mode=1 calls=4096 tsc_ticks=35970
- `px1-static-call-20261010a/summary.txt`: [    2.144832] PX1_CYCLES repeat=0 mode=2 calls=4096 tsc_ticks=94732
- `px1-static-call-20261010a/console.log.gz`: [    5.552237] PX1_RESULT workers=4 old_calls=93481204 new_calls=76295514 mixed=0 late=0 static_call_inline=1
- `px1-static-call-20261010a.tar.gz:artifact-counts`: regular_files=6
- `px1-static-call-20261010a.tar.gz:artifact-counts`: member_bytes=24305

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-static-call-20261010a.tar.gz.001.csv](px1-static-call-20261010a.tar.gz.001.csv).
