# u-loader-map-20261004.tar.gz

Recorded 2026-10-10 from `results/u-loader-map-20261004.tar.gz`. Run date 2026-10-04 (name); workstream U; stored allocation 27,467,776 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/LOADER-MAP-EXPORTS.md](../../archive/experiments/u-imports/LOADER-MAP-EXPORTS.md):

> All 120 map-linkage first failures advanced to a later barrier; none became
> admitted. The newly visible failures include native permission, invalid map
> FD, tracepoint relocation, invalid BPF form and pointer errors. Thus this
> change moved **0 compiled / 0 admitted / 0 composed** functions while
> removing a loader barrier. The latest separate composed route is still 23
> substituted / 20 exercised; runtime `D_L` was not rerun. Synthetic-entry
> admission is not live execution; arena compatibility isolates components
> but does not verify them.
>
> Raw staged-object table, decision table and KVM logs:
> `results/u-loader-map-20261004/full/`. The existing map-normalization host
> regression also passed under `results/u-loader-map-20261004/host-test/`.

Recorded command/input/tool observations:

- `u-loader-map-20261004/full/guest-6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Sun Oct  4 14:29:40 UTC 2026
- `u-loader-map-20261004/full/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Sun Oct  4 14:29:40 UTC 2026
- `u-loader-map-20261004/full/guest-3/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Sun Oct  4 14:29:40 UTC 2026

Observed results (source statements, including failed attempts):

- `u-loader-map-20261004/full/guest-6/guest.log`: libbpf: failed to find BTF for extern '__SCT__tp_func_contention_begin': -2
- `u-loader-map-20261004/full/guest-6/guest.log`: OPEN_FAIL -2
- `u-loader-map-20261004/full/decision-table.tsv`: rows=649
- `u-loader-map-20261004/full/decision-table.tsv`: counts.terminal_kind.libbpf_open=198
- `u-loader-map-20261004/full/decision-table.tsv`: counts.terminal_kind.verifier=432
- `u-loader-map-20261004/full/guest-2/guest.log`: libbpf: failed to load object '/objects/10375__unit__closure.o'
- `u-loader-map-20261004/full/guest-2/guest.log`: processed 14 insns (limit 1000000) max_states_per_insn 0 total_states 1 peak_states 1 mark_read 0
- `u-loader-map-20261004/full/guest-2/guest.log`: Kernel panic - not syncing: Attempted to kill init! exitcode=0x00000100

The extract contains 23,389 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 198 regular files and read 57 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [u-loader-map-20261004.tar.gz.001.csv](u-loader-map-20261004.tar.gz.001.csv), [u-loader-map-20261004.tar.gz.002.csv](u-loader-map-20261004.tar.gz.002.csv), [u-loader-map-20261004.tar.gz.003.csv](u-loader-map-20261004.tar.gz.003.csv).
