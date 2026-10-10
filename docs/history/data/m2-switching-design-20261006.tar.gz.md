# m2-switching-design-20261006.tar.gz

Recorded 2026-10-10 from `results/m2-switching-design-20261006.tar.gz`. Run date 2026-10-06 (name); lane M2; stored allocation 1,581,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> Raw: `results/m2-fifo-record-round-20261007.tar.gz` retains exact entry/table selection, all closure members and blockers, configured feature evidence and legacy outcomes. Original graph/ELF census: `results/m2-closure-census-20261006.tar.gz`; original source-structure inventory: `results/m2-switching-design-20261006.tar.gz`. Product-path inventory is a read-only C++ LLVM pass; Python only orchestrates and reports. No native binding, substitution, fallback or generator is used. Admission columns join recorded end-state closure outcomes (caller-checked fixture scopes), not a fresh candidate compile/load. KVM switching remains untested.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-switching-design-20261006/PARTITION.md`: Unmapped trace calls: 7; parse failures: 0. Merges: 0. This is the share of ftrace-visible calls on the recorded BusyBox workload, not all calls: inlined bodies, notrace code and unrecorded callers are outside it. It is not an end-state performance result.
- `m2-switching-design-20261006/STATUS.md`: **Full census:**20,965 LLVM bodies;497 ELF functions without an IR body. Read-only C++ pass, LLVM Object API image census, alias/cast-resolved call graph. [IDIOMS.md](IDIOMS.md) lists closure idioms, rejected-root dependencies, bottom-up leaf ranking and conditional design reach. Raw:`results/m2-closure-census-20261006.tar.gz`. No lowering or runtime built.
- `m2-switching-design-20261006/MILESTONE.md`: | Candidate | Entries | Known direct closure | Static callback envelope | Exact complete closure | Confirmed compiled + admitted closure members | Legacy individually emitted / loaded / unmeasured | Unavailable / indirect functions |
- `m2-switching-design-20261006/MILESTONE.md`: Legacy counts project the previous-cohort whole-round records by exact function name; they are not current-pin or end-state admissions, and may include test-entry plumbing. They cannot be subtracted from the closure as completed work. Unmeasured includes shared helpers outside that old census. Compiled + admitted means complete source bodies and all dependencies, no native imports, linked and admitted in the execution form.
- `m2-switching-design-20261006/MILESTONE.md`: Raw: `results/m2-switching-design-20261006.tar.gz` and input `results/m2-closure-census-20261006.tar.gz` retain exact entry/table selection, all closure members and blockers, original census inputs, source structure, configured feature evidence and legacy outcomes. Product-path inventory is a read-only C++ LLVM pass; Python only orchestrates and reports. No native binding, substitution, fallback or generator is used. No compilation/admission or KVM switching result is claimed by this census.
- `m2-switching-design-20261006/partition.json`: trace_parse_failures=0
- `m2-switching-design-20261006.tar.gz:artifact-counts`: regular_files=36
- `m2-switching-design-20261006.tar.gz:artifact-counts`: member_bytes=18429067

The extract contains 77,166 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 36 regular files and read 27 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- m2-switching-design-20261006/edges.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-switching-design-20261006.tar.gz.001.csv](m2-switching-design-20261006.tar.gz.001.csv), [m2-switching-design-20261006.tar.gz.002.csv](m2-switching-design-20261006.tar.gz.002.csv), [m2-switching-design-20261006.tar.gz.003.csv](m2-switching-design-20261006.tar.gz.003.csv), [m2-switching-design-20261006.tar.gz.004.csv](m2-switching-design-20261006.tar.gz.004.csv), [m2-switching-design-20261006.tar.gz.005.csv](m2-switching-design-20261006.tar.gz.005.csv), [m2-switching-design-20261006.tar.gz.006.csv](m2-switching-design-20261006.tar.gz.006.csv), [m2-switching-design-20261006.tar.gz.007.csv](m2-switching-design-20261006.tar.gz.007.csv), [m2-switching-design-20261006.tar.gz.008.csv](m2-switching-design-20261006.tar.gz.008.csv), [m2-switching-design-20261006.tar.gz.009.csv](m2-switching-design-20261006.tar.gz.009.csv).
