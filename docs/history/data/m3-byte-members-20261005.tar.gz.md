# m3-byte-members-20261005.tar.gz

Recorded 2026-10-10 from `results/m3-byte-members-20261005.tar.gz`. Run date 2026-10-05 (name); lane M3; stored allocation 5,648,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md):

> The canonical rerun in `results/m3-byte-members-20261005/` adds 161 exact IR
> access records without removing any. Components move 1,289 to 1,290 (828
> single-source, 453 shared/unresolved, nine table-only); the new candidate is
> `gate_struct`, with four member functions. Sixteen component records change.
> Typed imports move 16,201 to 16,213; unresolved imports move 203 to 204.
> All table assignments and all 584/1,031 BusyBox assignments remain unchanged.
> Median/max members remain three/984; all BTF layout hashes are unchanged.
> The field publication moves 9,037 to 9,042 rows: 5,878 owner candidates (+5),
> 2,325 ambiguous and 839 without writers. Existing field statuses and owners
> do not change. U scalar inputs move 3,373 to 3,377 (+4); eight rows added and
> four removed include updated writer sets. These are declaration inputs,
> not evidence of admission or exclusive ownership.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m3-byte-members-20261005/test-before.log`: AssertionError: set()
- `m3-byte-members-20261005/manifest.json.gz`: callback_registrations[1].status=btf_type_mismatch
- `m3-byte-members-20261005/field-delta.json`: ('acpi_subtable_header', '584b940d6486a45fdfe5173c09087a002d68f7cb6f920009e7586b2d3ce32098', 'length').before.status=ambiguous
- `m3-byte-members-20261005/field-delta.json`: ('acpi_subtable_header', '584b940d6486a45fdfe5173c09087a002d68f7cb6f920009e7586b2d3ce32098', 'length').before.reason=multiple_writer_sources
- `m3-byte-members-20261005/field-delta.json`: ('acpi_subtable_header', '584b940d6486a45fdfe5173c09087a002d68f7cb6f920009e7586b2d3ce32098', 'length').after.status=ambiguous
- `m3-byte-members-20261005/field-ownership.tsv`: outcomes[9041].reason=exact_writers_single_source
- `m3-byte-members-20261005.tar.gz:artifact-counts`: regular_files=39
- `m3-byte-members-20261005.tar.gz:artifact-counts`: member_bytes=19864022

The extract contains 229,434 observation/field/table rows from 33 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 39 regular files and read 40 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- m3-byte-members-20261005/declarations-added.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-byte-members-20261005/declarations-after.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-byte-members-20261005/views/callback-registrations.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-byte-members-20261005/views/unresolved-imports.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-byte-members-20261005/views/cross-imports.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-byte-members-20261005/declarations-removed.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-byte-members-20261005/declarations-before.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-byte-members-20261005.tar.gz.001.csv](m3-byte-members-20261005.tar.gz.001.csv), [m3-byte-members-20261005.tar.gz.002.csv](m3-byte-members-20261005.tar.gz.002.csv), [m3-byte-members-20261005.tar.gz.003.csv](m3-byte-members-20261005.tar.gz.003.csv), [m3-byte-members-20261005.tar.gz.004.csv](m3-byte-members-20261005.tar.gz.004.csv), [m3-byte-members-20261005.tar.gz.005.csv](m3-byte-members-20261005.tar.gz.005.csv), [m3-byte-members-20261005.tar.gz.006.csv](m3-byte-members-20261005.tar.gz.006.csv), [m3-byte-members-20261005.tar.gz.007.csv](m3-byte-members-20261005.tar.gz.007.csv), [m3-byte-members-20261005.tar.gz.008.csv](m3-byte-members-20261005.tar.gz.008.csv), [m3-byte-members-20261005.tar.gz.009.csv](m3-byte-members-20261005.tar.gz.009.csv), [m3-byte-members-20261005.tar.gz.010.csv](m3-byte-members-20261005.tar.gz.010.csv), [m3-byte-members-20261005.tar.gz.011.csv](m3-byte-members-20261005.tar.gz.011.csv), [m3-byte-members-20261005.tar.gz.012.csv](m3-byte-members-20261005.tar.gz.012.csv), [m3-byte-members-20261005.tar.gz.013.csv](m3-byte-members-20261005.tar.gz.013.csv), [m3-byte-members-20261005.tar.gz.014.csv](m3-byte-members-20261005.tar.gz.014.csv), [m3-byte-members-20261005.tar.gz.015.csv](m3-byte-members-20261005.tar.gz.015.csv), [m3-byte-members-20261005.tar.gz.016.csv](m3-byte-members-20261005.tar.gz.016.csv), [m3-byte-members-20261005.tar.gz.017.csv](m3-byte-members-20261005.tar.gz.017.csv), [m3-byte-members-20261005.tar.gz.018.csv](m3-byte-members-20261005.tar.gz.018.csv), [m3-byte-members-20261005.tar.gz.019.csv](m3-byte-members-20261005.tar.gz.019.csv), [m3-byte-members-20261005.tar.gz.020.csv](m3-byte-members-20261005.tar.gz.020.csv), [m3-byte-members-20261005.tar.gz.021.csv](m3-byte-members-20261005.tar.gz.021.csv), [m3-byte-members-20261005.tar.gz.022.csv](m3-byte-members-20261005.tar.gz.022.csv), [m3-byte-members-20261005.tar.gz.023.csv](m3-byte-members-20261005.tar.gz.023.csv), [m3-byte-members-20261005.tar.gz.024.csv](m3-byte-members-20261005.tar.gz.024.csv), [m3-byte-members-20261005.tar.gz.025.csv](m3-byte-members-20261005.tar.gz.025.csv), [m3-byte-members-20261005.tar.gz.026.csv](m3-byte-members-20261005.tar.gz.026.csv), [m3-byte-members-20261005.tar.gz.027.csv](m3-byte-members-20261005.tar.gz.027.csv), [m3-byte-members-20261005.tar.gz.028.csv](m3-byte-members-20261005.tar.gz.028.csv), [m3-byte-members-20261005.tar.gz.029.csv](m3-byte-members-20261005.tar.gz.029.csv), [m3-byte-members-20261005.tar.gz.030.csv](m3-byte-members-20261005.tar.gz.030.csv).
