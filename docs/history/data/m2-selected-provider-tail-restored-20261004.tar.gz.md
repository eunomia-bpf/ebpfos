# m2-selected-provider-tail-restored-20261004.tar.gz

Recorded 2026-10-10 from `results/m2-selected-provider-tail-restored-20261004.tar.gz`. Run date 2026-10-04 (name); lane M2; stored allocation 152,702,976 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/MAP-LEASE.md](../../../experiments/u-imports/MAP-LEASE.md):

> The full paired run uses the restored pinned 1,031-function cut at
> `results/m2-selected-provider-tail-restored-20261004/`, whose selected
> objects differ from the earlier 868-object U cut. Both variants load the
> same **869 compiled objects** on the same matching-source four-vCPU KVM
> image, with GCC 13.3-built static libbpf archives frozen before the run.
> The control archive is built from committed libbpf source; the other adds
> the arena-release helper. Both builds use the same tools UAPI header, now
> synced with the component flag in the kernel UAPI. The
> matching image SHA-256 is
> `c6bd1e7993ab1808310c0ecbf0e6808dc64b66d1489ab461e1a00e4508f39eb8`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-selected-provider-tail-restored-20261004/coverage.tsv`: counts.first_failure.unresolved_external_btf=111
- `m2-selected-provider-tail-restored-20261004/coverage.tsv`: counts.first_failure.unmapped_x86_operation=94
- `m2-selected-provider-tail-restored-20261004/coverage.tsv`: counts.first_failure.verifier_pointer_type=193
- `m2-selected-provider-tail-restored-20261004/coverage.tsv`: numeric.donor_calls.count=1031
- `m2-selected-provider-tail-restored-20261004/coverage.tsv`: numeric.indirect_calls.count=1031
- `m2-selected-provider-tail-restored-20261004/coverage.tsv`: numeric.native_calls.count=1031

The extract contains 77 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 871 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [m2-selected-provider-tail-restored-20261004.tar.gz.001.csv](m2-selected-provider-tail-restored-20261004.tar.gz.001.csv).
