# r-unified-failed-guest-report-20261005.tar.gz

Recorded 2026-10-10 from `results/r-unified-failed-guest-report-20261005.tar.gz`. Run date 2026-10-05 (name); lane R; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/UNIFIED.md](../../../docs/history/runtime-before-end-state/UNIFIED.md):

> An optional `report_command` receives the same environment after the
> guest driver, including a failed or timed-out driver, and writes the measured
> round report. The original guest error remains the round's error if reporting
> also rejects incomplete evidence; both diagnostics stay in their logs.
> M2's `record-unified-round.py --outcomes ... --guest-log ...` consumes the final
> compiler outcomes plus the real guest log. S's runner must report stock load,
> publication, installed entries, per-function compiled/fallback counters,
> BusyBox output equality, and guest exit. Use its real console log as evidence;
> the driver log is not a KVM execution result. Three host command tests in
> `test_unified_guest.py` cover failed-driver reporting, preserving the guest's
> first error and propagating a report failure after a successful driver. They
> make no KVM or admission claim; raw results are in
> `results/r-unified-failed-guest-report-20261005/host-tests.log`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-unified-failed-guest-report-20261005.tar.gz.001.csv](r-unified-failed-guest-report-20261005.tar.gz.001.csv).
