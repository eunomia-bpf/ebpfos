# sc-merge-write-domains-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-merge-write-domains-20261010.tar.gz`. Run date 2026-10-10 (name); workstream SC; stored allocation 1,175,552 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/sc-static-calls/STATUS.md](../../archive/experiments/sc-static-calls/STATUS.md):

> Core write-domain check: retaining a verified
> pointer-merge type changed none of 81 stores in three core functions.
> Candidate withheld; no product change or KVM run. Raw:
> `results/sc-merge-write-domains-20261010.tar.gz`;
> CSV. APIC and clock remain open.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-merge-write-domains-20261010/checks.json`: verdict=candidate withheld; no product edits or admission claim
- `sc-merge-write-domains-20261010.tar.gz:artifact-counts`: regular_files=48
- `sc-merge-write-domains-20261010.tar.gz:artifact-counts`: member_bytes=5201591

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 48 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [sc-merge-write-domains-20261010.tar.gz.001.csv](sc-merge-write-domains-20261010.tar.gz.001.csv).
