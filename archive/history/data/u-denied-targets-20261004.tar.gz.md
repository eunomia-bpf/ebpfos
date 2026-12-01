# u-denied-targets-20261004.tar.gz

Recorded 2026-10-10 from `results/u-denied-targets-20261004.tar.gz`. Run date 2026-10-04 (name); workstream U; stored allocation 35,856,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> Raw compiler coverage, binding tables, full and focused guest logs:
> `results/u-denied-targets-20261004/`. Guest kernel SHA-256 is
> `c6bd1e7993ab1808310c0ecbf0e6808dc64b66d1489ab461e1a00e4508f39eb8`;
> loader libbpf SHA-256 is
> `a4b7a53989d2d236ba5f45fc6f44c77de1ae4f617d320b75712e380b5f37c092`.
> The latest separate composed BusyBox route remains 23 substituted / 20
> exercised; no composed rerun or runtime `D_L` measurement was made here.
> Synthetic-entry admission is not live execution. Arena compatibility
> provides isolation, not verification.

Recorded command/input/tool observations:

- `u-denied-targets-20261004/full-guest/guest-6/guest.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sun Oct  4 11:32:09 UTC 2026
- `u-denied-targets-20261004/full-guest/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sun Oct  4 11:32:09 UTC 2026
- `u-denied-targets-20261004/full-guest/guest-3/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sun Oct  4 11:32:09 UTC 2026

Observed results (source statements, including failed attempts):

- `u-denied-targets-20261004/selected/coverage.tsv`: counts.first_failure.unresolved_external_btf=111
- `u-denied-targets-20261004/selected/coverage.tsv`: counts.first_failure.unmapped_x86_operation=93
- `u-denied-targets-20261004/selected/coverage.tsv`: rows=1031
- `u-denied-targets-20261004/cut/native-btf-functions.txt`: trace_raw_output_percpu_alloc_percpu_fail
- `u-denied-targets-20261004/cut/native-btf-functions.txt`: tracefs_failed_creating
- `u-denied-targets-20261004/cut/native-btf-functions.txt`: tty_ldisc_failto

The extract contains 101,993 observation/field/table rows from 138 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,040 regular files and read 2,808 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [u-denied-targets-20261004.tar.gz.001.csv](u-denied-targets-20261004.tar.gz.001.csv), [u-denied-targets-20261004.tar.gz.002.csv](u-denied-targets-20261004.tar.gz.002.csv), [u-denied-targets-20261004.tar.gz.003.csv](u-denied-targets-20261004.tar.gz.003.csv), [u-denied-targets-20261004.tar.gz.004.csv](u-denied-targets-20261004.tar.gz.004.csv), [u-denied-targets-20261004.tar.gz.005.csv](u-denied-targets-20261004.tar.gz.005.csv), [u-denied-targets-20261004.tar.gz.006.csv](u-denied-targets-20261004.tar.gz.006.csv), [u-denied-targets-20261004.tar.gz.007.csv](u-denied-targets-20261004.tar.gz.007.csv), [u-denied-targets-20261004.tar.gz.008.csv](u-denied-targets-20261004.tar.gz.008.csv), [u-denied-targets-20261004.tar.gz.009.csv](u-denied-targets-20261004.tar.gz.009.csv), [u-denied-targets-20261004.tar.gz.010.csv](u-denied-targets-20261004.tar.gz.010.csv), [u-denied-targets-20261004.tar.gz.011.csv](u-denied-targets-20261004.tar.gz.011.csv).
