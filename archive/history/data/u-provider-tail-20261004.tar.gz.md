# u-provider-tail-20261004.tar.gz

Recorded 2026-10-10 from `results/u-provider-tail-20261004.tar.gz`. Run date 2026-10-04 (name); workstream U; stored allocation 7,458,816 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/CUT-TYPED-REGISTRATION.md](../../archive/experiments/u-imports/CUT-TYPED-REGISTRATION.md):

> Raw generation reports, kernel builds, focused and full guest logs, and
> the new decision table: `results/u-pointer-kfunc-20261004/`. The old
> comparison is `results/u-provider-tail-20261004/`. The latest separate
> composed run remains 23 substituted / 20 exercised, with no composed
> rerun or runtime `D_L` measurement on this image. Synthetic-entry
> admission is not live execution; arena isolation is not verification.

Recorded command/input/tool observations:

- `u-provider-tail-20261004/full-guest/guest-6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 08:52:07 UTC 2026
- `u-provider-tail-20261004/full-guest/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 08:52:07 UTC 2026
- `u-provider-tail-20261004/full-guest/guest-3/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 08:52:07 UTC 2026

Observed results (source statements, including failed attempts):

- `u-provider-tail-20261004/selected/coverage.tsv`: counts.first_failure.unresolved_external_btf=38
- `u-provider-tail-20261004/selected/coverage.tsv`: counts.first_failure.unmapped_x86_operation=94
- `u-provider-tail-20261004/decision-table.tsv`: rows=692
- `u-provider-tail-20261004/decision-table.tsv`: counts.terminal_kind.libbpf_open=206
- `u-provider-tail-20261004/decision-table.tsv`: counts.terminal_kind.verifier=466
- `u-provider-tail-20261004/two/native-btf-functions.txt`: trace_raw_output_percpu_alloc_percpu_fail
- `u-provider-tail-20261004/two/native-btf-functions.txt`: tracefs_failed_creating
- `u-provider-tail-20261004/two/native-btf-functions.txt`: tty_ldisc_failto

The extract contains 54,579 observation/field/table rows from 33 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 214 regular files and read 138 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [u-provider-tail-20261004.tar.gz.001.csv](u-provider-tail-20261004.tar.gz.001.csv), [u-provider-tail-20261004.tar.gz.002.csv](u-provider-tail-20261004.tar.gz.002.csv), [u-provider-tail-20261004.tar.gz.003.csv](u-provider-tail-20261004.tar.gz.003.csv), [u-provider-tail-20261004.tar.gz.004.csv](u-provider-tail-20261004.tar.gz.004.csv), [u-provider-tail-20261004.tar.gz.005.csv](u-provider-tail-20261004.tar.gz.005.csv), [u-provider-tail-20261004.tar.gz.006.csv](u-provider-tail-20261004.tar.gz.006.csv).
