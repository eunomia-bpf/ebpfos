# rt-time-load-failure-arrivals-regression-20261013-01.tar.gz

Recorded 2026-10-10 from `results/rt-time-load-failure-arrivals-regression-20261013-01.tar.gz`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/README.md](../../archive/experiments/rt-component-runtime/README.md):

> ```sh
> python3 archive/experiments/rt-component-runtime/run_time.py --load-failure --out results/rt-time-load-failure-new
> python3 archive/experiments/rt-component-runtime/run_time.py --arrivals --out results/rt-time-load-failure-regression-new
> python3 archive/experiments/rt-component-runtime/extract_time_load_failure.py --run results/rt-time-load-failure-new --regression results/rt-time-load-failure-regression-new --attempt results/rt-time-load-failure-arrivals-regression-20261013-01
> ```

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-time-load-failure-arrivals-regression-20261013-01/expanded-retirement.json.gz`: reason=host selection failed before any work file; compressed snapshots and traceback retained
- `rt-time-load-failure-arrivals-regression-20261013-01/host-launch.log.gz`: FileNotFoundError: [Errno 2] No such file or directory: '/workspaces/repository/results/wk-20261013T184705Z/units/6180.bc.gz'
- `rt-time-load-failure-arrivals-regression-20261013-01/failure.log.gz`: FileNotFoundError: [Errno 2] No such file or directory: '/workspaces/repository/results/wk-20261013T184705Z/units/6180.bc.gz'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 54 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-time-load-failure-arrivals-regression-20261013-01.tar.gz.001.csv](rt-time-load-failure-arrivals-regression-20261013-01.tar.gz.001.csv).
