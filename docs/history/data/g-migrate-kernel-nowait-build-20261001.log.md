# g-migrate-kernel-nowait-build-20261001.log

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/g-migrate-kernel-nowait-build-20261001.log`. Run date 2026-10-01 (name); lane G; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/g-migrate/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/g-migrate/README.md):

> Kernel `cc4d44200` also makes W's wait imports return `-EAGAIN` in a routed
> component iterator's nonblocking attempt. The route can then release its
> gate and park on the same wait object. This path built in
> `results/g-migrate-kernel-nowait-build-20261001.log`; the KVM run above
> exercises the native route, so compiled-provider wait execution is pending.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `g-migrate-kernel-nowait-build-20261001.log`: Kernel: arch/x86/boot/bzImage is ready  (#23)

The extract contains 1 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [g-migrate-kernel-nowait-build-20261001.log.key-001.csv](g-migrate-kernel-nowait-build-20261001.log.key-001.csv).
