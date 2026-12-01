# v-form-origin-20261005.tar.gz

Recorded 2026-10-10 from `results/v-form-origin-20261005.tar.gz`. Run date 2026-10-05 (name); workstream V; stored allocation 1,966,305,280 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw source/plugin snapshots, differential results, object comparisons,
> compiler failures, coverage and KVM logs are retained under
> `results/v-form-origin-20261005.tar.gz`. Early verbose guests hit the 4 MiB
> log buffer or the case timeout while printing libbpf tables. Those failures
> remain recorded. Exact objects are retried with log level 1 and libbpf DEBUG
> printing disabled; WARN/ERROR and verifier output remain. Later guests save
> complete loader output on the guest filesystem, transfer it compressed, and
> decode it before parsing; both wire and decoded logs remain. Six corrupted transport blocks were
> flagged and replayed; the replay retains kernel printk separately through
> dmesg and has no decoding failures. No undecided timeout or corrupt log is
> included as a terminal rejection. This changes
> output transport only. Completed guests are stopped after `F_GUEST_END`;
> the full census retains its earlier post-marker exit-helper failure and init
> panic. The interrupted generator-dependent scope trial is archived without
> an admission claim. No checker semantics, flags or limits changed.

Recorded command/input/tool observations:

- `v-form-origin-20261005/candidate-v2/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `v-form-origin-20261005/candidate-v2/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/v-form-origin-20261005/candidate-v2/work/3551/optimized.bc -o /workspaces/repository/results/v-form-origin-20261005/candidate-v2/objects/3551.o
- `v-form-origin-20261005/candidate-v2/work/11642/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/v-form-origin-20261005/candidate-v2/work/11642/optimized.bc -o /workspaces/repository/results/v-form-origin-20261005/candidate-v2/objects/11642.o

Observed results (source statements, including failed attempts):

- `v-form-origin-20261005/candidate-v2/guests/0/guest.log`: libbpf: object '747__unit__clos': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `v-form-origin-20261005/candidate-v2/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `v-form-origin-20261005/debug-test-old-failure.log`: assert "ignoring invalid debug info" not in described.stderr
- `v-form-origin-20261005/debug-wire-final.log`: LOG_RETRY 30 ['13298', '18243'] admitted 0 complete True
- `v-form-origin-20261005/debug-wire-final.log`: FINAL_DEBUG 182 compiled 163 admitted 0
- `v-form-origin-20261005/cache/cache/native-btf-functions.txt`: trace_raw_output_percpu_alloc_percpu_fail
- `v-form-origin-20261005/cache/cache/native-btf-functions.txt`: tracefs_failed_creating
- `v-form-origin-20261005/cache/cache/native-btf-functions.txt`: tty_ldisc_failto

The extract contains 84,229 observation/field/table rows from 108 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 10,837 regular files and read 8,823 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-form-origin-20261005.tar.gz.001.csv](v-form-origin-20261005.tar.gz.001.csv), [v-form-origin-20261005.tar.gz.002.csv](v-form-origin-20261005.tar.gz.002.csv), [v-form-origin-20261005.tar.gz.003.csv](v-form-origin-20261005.tar.gz.003.csv), [v-form-origin-20261005.tar.gz.004.csv](v-form-origin-20261005.tar.gz.004.csv), [v-form-origin-20261005.tar.gz.005.csv](v-form-origin-20261005.tar.gz.005.csv), [v-form-origin-20261005.tar.gz.006.csv](v-form-origin-20261005.tar.gz.006.csv), [v-form-origin-20261005.tar.gz.007.csv](v-form-origin-20261005.tar.gz.007.csv), [v-form-origin-20261005.tar.gz.008.csv](v-form-origin-20261005.tar.gz.008.csv), [v-form-origin-20261005.tar.gz.009.csv](v-form-origin-20261005.tar.gz.009.csv), [v-form-origin-20261005.tar.gz.010.csv](v-form-origin-20261005.tar.gz.010.csv).
