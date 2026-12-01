# g-migrate-kernel-nowait-build-20261001.log

Recorded 2026-10-10 from `results/g-migrate-kernel-nowait-build-20261001.log`. Run date 2026-10-01 (name); workstream G; stored allocation 4,096 bytes.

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
- `g-migrate-kernel-nowait-build-20261001.log:artifact-counts`: regular_files=1
- `g-migrate-kernel-nowait-build-20261001.log:artifact-counts`: member_bytes=1966

The extract contains 4 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [g-migrate-kernel-nowait-build-20261001.log.001.csv](g-migrate-kernel-nowait-build-20261001.log.001.csv).
