# u-copy-regression-20261010

Recorded 2026-10-10 from `results/u-copy-regression-20261010`. Run date 2026-10-10 (name); lane U; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [tests/record-copy-regression/README.md](../../../tests/record-copy-regression/README.md):

> The raw archive `results/u-copy-regression-20261010.tar.gz` contains the small
> original source unit, frozen/corrected units, compiler identities and exact
> build/replay commands. Prepare the original unit with each `units` binary,
> extract its single function, run the frozen `001808Z` lowering stages (use the
> corrected `arg-packets.so` for the corrected variant), then the frozen WK driver
> and BPF codegen. `null-entry.cpp` clones only the diagnostic caller and supplies
> NULL to the second argument; the Linux body stays unchanged. Compile
> `native.c` with the **original** unit's x86 object and `control.cpp` with libbpf.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-copy-regression-20261010/summary.json`: initial_BTF_failures_retained=true
- `u-copy-regression-20261010/summary.json`: existing_scalar_packet_suite_passed=true

The extract contains 26 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-copy-regression-20261010.001.csv](u-copy-regression-20261010.001.csv).
