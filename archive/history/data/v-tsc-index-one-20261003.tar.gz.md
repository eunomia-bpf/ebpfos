# v-tsc-index-one-20261003.tar.gz

Recorded 2026-10-10 from `results/v-tsc-index-one-20261003.tar.gz`. Run date 2026-10-03 (name); workstream V; stored allocation 1,933,312 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> A second generic late-IR trial expanded three volatile loads from a two-entry
> per-CPU array with a proven `index & 1` into separate constant-offset reads.
> For `update_rq_clock`, the stock verifier then reached unbounded arithmetic
> on the synthetic 4096-byte entry-root map and still rejected it. The selected
> KVM run is `results/v-tsc-index-one-20261003/` (**1 BPF / 0 admitted**).
> This trial was also discarded; the synthetic map cannot supply the live native
> pointer or a bound for that later access. Neither trial changed verifier code,
> limits, or kernel source. The frozen 999-function result remains **260 BPF /
> 101 admitted** from the prior run; it was not rerun here because no compiler
> rule was retained. No additional composed BusyBox function was measured.

Recorded command/input/tool observations:

- `v-tsc-index-one-20261003/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sat Oct  3 22:21:38 UTC 2026

Observed results (source statements, including failed attempts):

- `v-tsc-index-one-20261003/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `v-tsc-index-one-20261003/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `v-tsc-index-one-20261003/guests/0/qemu-exit-code.txt`: 0
- `v-tsc-index-one-20261003/coverage.tsv`: numeric.internal_calls.count=1
- `v-tsc-index-one-20261003/coverage.tsv`: numeric.donor_calls.count=1
- `v-tsc-index-one-20261003/coverage.tsv`: numeric.indirect_calls.count=1

The extract contains 77 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 11 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [v-tsc-index-one-20261003.tar.gz.001.csv](v-tsc-index-one-20261003.tar.gz.001.csv).
