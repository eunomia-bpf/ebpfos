# r-pair-result-20261004.tar.gz

Recorded 2026-10-10 from `results/r-pair-result-20261004.tar.gz`. Run date 2026-10-04 (name); workstream R; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-canonical.md](../../../docs/history/runtime-before-end-state/composed-canonical.md):

> `timestamp_truncate` compiled, passed the guest's stock verifier, and made
> **95 compiled calls**. In a real four-vCPU, 3-GiB KVM guest, all **25**
> selected providers admitted and **23** were exercised; they made **682**
> compiled calls, with zero native fallbacks and trace drops/overruns. Native
> and substituted BusyBox output matched exactly, `first_divergence=-1`, and
> `COMPOSED_GUEST_EXIT 0`. Raw:
> `results/r-pair-result-20261004/twentyfive/console.log`. Image SHA-256:
> `48c1ad14c63425a9b955b22a653733802a7d52a830d831d52143714eb2739326`.
> All 96 generated stub signatures matched the final image BTF. The 101-name
> cohort's BTF ABI eligibility on this diagnostic image moved **97 to 99**.

Recorded command/input/tool observations:

- `r-pair-result-20261004/twentyfive/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Sun Oct  4 06:05:47 UTC 2026

Observed results (source statements, including failed attempts):

- `r-pair-result-20261004/twentyfive/console.log`: COMPOSED_RESULT selected=25 substituted=25 exercised=23 compiled_calls=682 trace_calls=96449 native_trace_calls=83479 share=0.007071 first_divergence=-1
- `r-pair-result-20261004/twentyfive/console.log`: libbpf: BTF loading error: -22
- `r-pair-result-20261004/twentyfive/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-pair-result-20261004/twentyfive/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-pair-result-20261004/selection/unsupported.tsv`: rows=2
- `r-pair-result-20261004/selection/unsupported.tsv`: counts.reason.BTF type 20795 is a by-value UNION=1
- `r-pair-result-20261004/selection/unsupported.tsv`: counts.reason.init_once.15443: expected one BTF FUNC, found 0=1

The extract contains 47 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [r-pair-result-20261004.tar.gz.001.csv](r-pair-result-20261004.tar.gz.001.csv).
