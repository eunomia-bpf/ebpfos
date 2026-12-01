# m2-busybox-percpu16-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 2 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive was already removed before this defect was found; no fresh reread is claimed. See [m2-busybox-percpu16-20261002.tar.gz.header-audit.csv](m2-busybox-percpu16-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/m2-busybox-percpu16-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M2; stored allocation 199,208,960 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> This is the **complete ftrace-visible call tree for that one pipe write**,
> in entry order (indentation is call depth). Inlined and uninstrumented calls
> are outside ftrace's view. Status comes from the latest complete same-image
> 1,021-function run, `results/m2-busybox-percpu16-20261002/full-local/coverage.tsv`.
> The reason column is that run's first preflight stop; a named callee is in
> the extracted direct-call closure, and a blank class means the exact x86
> form has no classified KOperation yet.

From [experiments/m2-busybox-set/percpu16-round.md](../../../experiments/m2-busybox-set/percpu16-round.md):

> `ksoftirqd_should_run` alone moved from `unmapped_x86_operation` to a BPF
> ELF admitted by the stock verifier: **+1 compiled, +1 admitted**. No compiled
> or admitted function was lost. One already rejected function changed its
> libbpf failure label without changing either count. Both arms' two guest
> batches reached `F_GUEST_END`. Raw coverage, compiler logs, and guest logs:
> `results/m2-busybox-percpu16-20261002/full-control/` and
> `results/m2-busybox-percpu16-20261002/full-local/`.

Recorded command/input/tool observations:

- `m2-busybox-percpu16-20261002/full-local/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-percpu16-20261002/full-local/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-percpu16-20261002/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-percpu16-20261002/full-control/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-percpu16-20261002/full-control/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-busybox-percpu16-20261002/full-local/guests/0/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `m2-busybox-percpu16-20261002/full-local/guests/1/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `m2-busybox-percpu16-20261002/full-local/coverage.tsv`: counts.first_failure.unmapped_x86_operation=882
- `m2-busybox-percpu16-20261002/full-local/coverage.tsv`: counts.first_failure.unresolved_external_btf=20
- `m2-busybox-percpu16-20261002/full-local/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `m2-busybox-percpu16-20261002/full-local/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `m2-busybox-percpu16-20261002/full-local/inventory/functions.tsv`: numeric.indirect_calls.count=20774
- `m2-busybox-percpu16-20261002/full-local/preflight.tsv`: counts.reason_id.12445=705
- `m2-busybox-percpu16-20261002/full-local/preflight.tsv`: counts.reason_id.3=1
- `m2-busybox-percpu16-20261002/full-local/preflight.tsv`: counts.reason_id.4=1
- `m2-busybox-percpu16-20261002/full-control/machine-table.tsv`: counts.kind.asm=572
- `m2-busybox-percpu16-20261002/full-control/machine-table.tsv`: counts.kind.intrinsic=2
- `m2-busybox-percpu16-20261002/full-control/machine-table.tsv`: counts.kind.module_asm=384
- `m2-busybox-percpu16-20261002/full-control/machine-table.tsv`: counts.call_kind.call=563
- `m2-busybox-percpu16-20261002/full-control/machine-table.tsv`: counts.call_kind.callbr=11
- `m2-busybox-percpu16-20261002/full-control/machine-table.tsv`: counts.call_kind.module=384

The extract contains 25,260 observation/field/table rows from 21 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 666 regular files and read 71 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m2-busybox-percpu16-20261002.tar.gz.key-001.csv](m2-busybox-percpu16-20261002.tar.gz.key-001.csv), [m2-busybox-percpu16-20261002.tar.gz.key-002.csv](m2-busybox-percpu16-20261002.tar.gz.key-002.csv), [m2-busybox-percpu16-20261002.tar.gz.key-003.csv](m2-busybox-percpu16-20261002.tar.gz.key-003.csv).
