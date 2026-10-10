# r-entry-optimize-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/r-entry-optimize-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 1,822,720 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/entry-optimize-metric.md](../../../docs/history/runtime-before-end-state/entry-optimize-metric.md):

> Control and candidate used the same linked IR, KOperation table, plugins, and
> Linux 7.1.8 image, SHA-256
> `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
> Clang/LLVM was Ubuntu 18.1.3. Six real 4-vCPU, 3-GiB KVM guest batches ended
> with `F_GUEST_END`. Compact raw coverage, compiler logs, guest output, and
> exact input hashes are in `results/r-entry-optimize-20261003/full/`.

Recorded command/input/tool observations:

- `r-entry-optimize-20261003/full/candidate/guest-2.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `r-entry-optimize-20261003/full/candidate/run.log`: candidate 844 109 __mod_zone_page_state codegen_failed
- `r-entry-optimize-20261003/full/candidate/coverage.tsv`: counts.first_failure.unmapped_x86_operation=724
- `r-entry-optimize-20261003/full/candidate/coverage.tsv`: counts.first_failure.unresolved_external_btf=67
- `r-entry-optimize-20261003/full/candidate/coverage.tsv`: counts.first_failure.verifier_pointer_type=33
- `r-entry-optimize-20261003/full/manifest.json`: counts.control.selected=993
- `r-entry-optimize-20261003/full/manifest.json`: counts.control.compiled=231
- `r-entry-optimize-20261003/full/manifest.json`: counts.control.verified=76
- `r-entry-optimize-20261003/full/manifest.json`: counts.candidate.selected=993
- `r-entry-optimize-20261003/full/manifest.json`: counts.candidate.compiled=234
- `r-entry-optimize-20261003/full/manifest.json`: counts.candidate.verified=85
- `r-entry-optimize-20261003/full/control/coverage.tsv`: counts.first_failure.verifier_reject=4
- `r-entry-optimize-20261003/full/control/coverage.tsv`: counts.first_failure.builtin_memcpy=1
- `r-entry-optimize-20261003/full/control/coverage.tsv`: counts.first_failure.bpf_call_abi=2
- `r-entry-optimize-20261003/full/control/coverage.tsv`: numeric.internal_calls.count=993
- `r-entry-optimize-20261003/full/control/coverage.tsv`: numeric.donor_calls.count=993
- `r-entry-optimize-20261003/full/control/coverage.tsv`: numeric.indirect_calls.count=993

The extract contains 34,098 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 15 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- r-entry-optimize-20261003/full/candidate/guest-1.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-entry-optimize-20261003/full/candidate/guest-0.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-entry-optimize-20261003/full/control/guest-1.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-entry-optimize-20261003/full/control/guest-0.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-entry-optimize-20261003/full/control/guest-2.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read

CSV extracts: [r-entry-optimize-20261003.tar.gz.key-001.csv](r-entry-optimize-20261003.tar.gz.key-001.csv), [r-entry-optimize-20261003.tar.gz.key-002.csv](r-entry-optimize-20261003.tar.gz.key-002.csv), [r-entry-optimize-20261003.tar.gz.key-003.csv](r-entry-optimize-20261003.tar.gz.key-003.csv), [r-entry-optimize-20261003.tar.gz.key-004.csv](r-entry-optimize-20261003.tar.gz.key-004.csv).
