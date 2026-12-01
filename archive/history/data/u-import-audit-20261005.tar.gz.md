# u-import-audit-20261005.tar.gz

Recorded 2026-10-10 from `results/u-import-audit-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 294,912 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/TRACING-IMPORTS.md](../../archive/experiments/u-imports/TRACING-IMPORTS.md):

> On the pinned `de109b8a1` cut manifest, 1,500 distinct imports included 79
> BTF-eligible syscall imports; the body proof retained four for tracing, across
> nine cut sites. A three-root orchestrated two-cut run generated three of the
> four and kept each as a native candidate. The syscall include stayed byte
> identical before and after. The test fixture excludes an unknown call, a
> volatile read and a global write. Raw C++ tables, fixture log and two-cut
> output: `results/u-import-audit-20261005/`.

Recorded command/input/tool observations:

- `u-import-audit-20261005/tracing-guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #14 SMP PREEMPT Mon Oct  5 09:02:02 UTC 2026
- `u-import-audit-20261005/tracing-guest-final.log`: Booting from ROM...
Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #15 SMP PREEMPT Mon Oct  5 09:06:13 UTC 2026
- `u-import-audit-20261005/tracing-guest-variant.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #15 SMP PREEMPT Mon Oct  5 09:06:13 UTC 2026

Observed results (source statements, including failed attempts):

- `u-import-audit-20261005/tracing-guest.log`: libbpf: prog 'tracing_import_probe': BPF program load failed: -EACCES
- `u-import-audit-20261005/tracing-guest.log`: libbpf: prog 'tracing_import_probe': failed to load: -EACCES
- `u-import-audit-20261005/tracing-guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-import-audit-20261005/tracing-guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-import-audit-20261005/integrated/whole-0.log`: indirect_candidates	tty_ldisc_failto	2934	2	struct.tty_ldisc_ops:2
- `u-import-audit-20261005/integrated/whole-0.log`: indirect_candidates	input_pass_values	3613	74	type
- `u-import-audit-20261005/integrated/whole-0.log`: indirect_candidates	input_pass_values	3614	74	type

The extract contains 18,278 observation/field/table rows from 6 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 42 regular files and read 27 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-import-audit-20261005.tar.gz.001.csv](u-import-audit-20261005.tar.gz.001.csv), [u-import-audit-20261005.tar.gz.002.csv](u-import-audit-20261005.tar.gz.002.csv).
