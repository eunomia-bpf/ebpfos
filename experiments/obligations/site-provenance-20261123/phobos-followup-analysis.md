# Retained phobos populations for item 19

The three requested populations have real retained-input runs and exported reports. The image remains c6426300d8; no producer, kernel/Native/AOT, compiler, verifier, JIT or application build runs. Each replay uses the unchanged 6,144 MiB/four-vCPU/four-worker/60-CPU-second/log15/16-MiB settings. phobos-followup-jobs.csv, the exact request/receipt files and CLI previews identify every job and zero worker CC/LD/AR counts. phobos-build-evidence.json retains the standalone make-n preview with zero build lines.

| Population | Reports | Checker accepted | Checker rejected | Open |
|---|---:|---:|---:|---:|
| Original self-comparison, 2188 | 2,098 | 2,098 | 0 | 0 |
| Legitimate originals/changes, Native 2182 | 14 | 5 | 6 | 3 |
| Legitimate originals/changes, AOT 2183 | 14 | 5 | 5 | 4 |
| Retained real-fix TU variants, Native 2184 | 168 | 2 | 2 | 164 |

These are checker outcomes, not normal verifier verdicts or execution safety proofs. The legitimate population includes seven originals and seven changes on each image. Its findings on legitimate versions need VERIFY's interpretation; they are not silently called true safety violations. Host report jobs 2192/2193 retain the complete findings and pending reasons. Original self-comparison reads 1971's retained 2,098 rows and unchanged ELF/BTF, with no guest replay. Its identity-policy acceptance is reflexivity under existing assumptions. The nine incomplete verbose histories keep their separate log_truncated fields. Initial host job 2181 records 2,098 open results because the existing bpftool executable was absent from PATH. A symlink exposes the kept build/bpftool binary; qualified job 2188 produces the table above, with no compilation. The initial report remains under raw/site-original-self-20261123/run-0.

Inner loader results matter independently of the outer replay exit code. Native legitimate replay returns 137 after retaining 14 submitted-buffer captures; AOT returns zero with 14 captures. Real-fix Native replay returns 137 after 21 captures. Its normal per-version rows are 4 verified, 1 rejected, 16 load-infrastructure and 147 incomplete. Signal-9 termination is recorded; the retained evidence does not identify its cause. All requested 103 pairs and absent halves remain in replay.json's retained_selection. The note-delta report leaves all 103 pairs open. TU variants are not additional requested fixes. There is no AOT real-fix replay yet.

Deliveries:

- self-phobos-2188: versions.csv and complete report.json.gz, plus ancillary CSVs.
- legitimate-phobos-20261123: both image replay plans, origins, original objects/BTF and maps, exact submitted buffers/BTF, full ordinary and verbose records and logs, review tables and report.
- real-fixes-phobos-20261123: corresponding Native evidence, retained 103-pair plan, explicit missing/incomplete records and note-delta tables.

Both replay exports include transported-files.json and deliveries.json. The latter feeds the existing delivered reader; delivered-review.json uses the committed relative layout. Original absolute paths remain evidence data and are mapped to complete compressed input files. Jobs 2194/2195 perform transport only. Raw guests and original evidence stay on phobos. VERIFY owns interpretation, follow-up contracts and the designated safety paragraph; this delivery leaves that paragraph unchanged.
