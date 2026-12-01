# u-global-data-probe-20261004.tar.gz

Recorded 2026-10-10 from `results/u-global-data-probe-20261004.tar.gz`. Run date 2026-10-04 (name); workstream U; stored allocation 159,928,320 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The unchanged cut objects and registration image were rerun in nine
> four-vCPU KVM batches: **891 compiled / 224 admitted**, **165** native
> permission first failures, **0** exclusive-map failures, and **0**
> unregistered KOperation failures. Case 14092's console log spliced an RCU
> stall into both its `PROGRAM PASS` and case-return lines, initially making
> the parser count 223. Its intact `LOAD_RESULT 0` and a focused one-case
> guest retry both show admission; the parser now uses that load result when
> the human-readable lines are torn. The corrected rerun has exactly the same
> admitted IDs as the prior complete run. Raw evidence and hashes:
> `results/u-program-fields-20261005/`; prior run:
> `results/u-global-data-probe-20261004/full891/`.

Recorded command/input/tool observations:

- `u-global-data-probe-20261004/single-trial/guest-0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct  4 22:31:14 UTC 2026
- `u-global-data-probe-20261004/full891/guest-6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct  4 22:31:14 UTC 2026
- `u-global-data-probe-20261004/full891/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct  4 22:31:14 UTC 2026

Observed results (source statements, including failed attempts):

- `u-global-data-probe-20261004/single-trial/guest-0/guest.log`: libbpf: object '1316__unit__clo': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `u-global-data-probe-20261004/single-trial/guest-0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `u-global-data-probe-20261004/single-trial/map-exports.tsv`: rows=1
- `u-global-data-probe-20261004/single-trial/guest-0/qemu-exit-code.txt`: 0
- `u-global-data-probe-20261004/single-trial/guest-0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-global-data-probe-20261004/source-audit.tsv`: outcomes[221].status=probe_only
- `u-global-data-probe-20261004/source-audit.tsv`: outcomes[222].status=source_body
- `u-global-data-probe-20261004/source-audit.tsv`: outcomes[223].status=source_body

The extract contains 34,967 observation/field/table rows from 23 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 981 regular files and read 75 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [u-global-data-probe-20261004.tar.gz.001.csv](u-global-data-probe-20261004.tar.gz.001.csv), [u-global-data-probe-20261004.tar.gz.002.csv](u-global-data-probe-20261004.tar.gz.002.csv), [u-global-data-probe-20261004.tar.gz.003.csv](u-global-data-probe-20261004.tar.gz.003.csv), [u-global-data-probe-20261004.tar.gz.004.csv](u-global-data-probe-20261004.tar.gz.004.csv).
