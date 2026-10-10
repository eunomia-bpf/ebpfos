# r-entry-inline-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/r-entry-inline-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 1,617,920 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/entry-inline-metric.md](../../../docs/history/runtime-before-end-state/entry-inline-metric.md):

> Six real KVM guest batches used four vCPUs and 3 GiB each. Every guest log has
> `F_GUEST_END`; the compiler and verifier failures remain in the raw logs at
> `results/r-entry-inline-20261003/merged/` (coverage, compressed guest output,
> and exact source/plugin hashes in `manifest.json`). This result measures
> standalone admission of the exact set, not composed BusyBox execution.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `r-entry-inline-20261003/merged/control-shared/coverage.tsv`: counts.first_failure.unmapped_x86_operation=724
- `r-entry-inline-20261003/merged/control-shared/coverage.tsv`: counts.first_failure.unresolved_external_btf=65
- `r-entry-inline-20261003/merged/control-shared/coverage.tsv`: counts.first_failure.verifier_pointer_type=41
- `r-entry-inline-20261003/merged/control-shared/coverage.tsv`: counts.first_failure.=75
- `r-entry-inline-20261003/merged/control-shared/coverage.tsv`: counts.first_failure.verifier_invalid_access=33
- `r-entry-inline-20261003/merged/control-shared/coverage.tsv`: counts.first_failure.unmapped_inline_asm=38
- `r-entry-inline-20261003/merged/candidate-shared/coverage.tsv`: counts.first_failure.builtin_memcpy=1
- `r-entry-inline-20261003/merged/candidate-shared/coverage.tsv`: counts.first_failure.backend_select=1
- `r-entry-inline-20261003/merged/candidate-shared/coverage.tsv`: counts.first_failure.bpf_call_abi=2
- `r-entry-inline-20261003/merged/candidate-shared/coverage.tsv`: numeric.internal_calls.count=993
- `r-entry-inline-20261003/merged/candidate-shared/coverage.tsv`: numeric.donor_calls.count=993
- `r-entry-inline-20261003/merged/candidate-shared/coverage.tsv`: numeric.indirect_calls.count=993

The extract contains 33,953 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 18 regular files and read 18 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- r-entry-inline-20261003/merged/control-shared/guest-1.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-entry-inline-20261003/merged/control-shared/guest-0.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-entry-inline-20261003/merged/control-shared/guest-2.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-entry-inline-20261003/merged/candidate-shared/guest-1.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-entry-inline-20261003/merged/candidate-shared/guest-0.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-entry-inline-20261003/merged/candidate-shared/guest-2.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read

CSV extracts: [r-entry-inline-20261003.tar.gz.key-001.csv](r-entry-inline-20261003.tar.gz.key-001.csv), [r-entry-inline-20261003.tar.gz.key-002.csv](r-entry-inline-20261003.tar.gz.key-002.csv), [r-entry-inline-20261003.tar.gz.key-003.csv](r-entry-inline-20261003.tar.gz.key-003.csv), [r-entry-inline-20261003.tar.gz.key-004.csv](r-entry-inline-20261003.tar.gz.key-004.csv).
