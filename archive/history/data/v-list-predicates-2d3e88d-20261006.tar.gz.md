# v-list-predicates-2d3e88d-20261006.tar.gz

Recorded 2026-10-10 from `results/v-list-predicates-2d3e88d-20261006.tar.gz`. Run date 2026-10-06 (name); workstream V; stored allocation 88,514,560 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw evidence: `results/v-list-predicates-2d3e88d-20261006.tar.gz`, containing
> both images/ELFs/maps/configs, all six completed guest transcripts, all emitted
> objects and source cuts, effective commands, source snapshots, the frozen C++
> tools, workloads, the import/ABI reports and the cache-failure diagnosis.
> Large whole-kernel IR remains canonical. The one active build variant reuses
> its Kbuild output; completed cuts and source snapshots are retired after
> archive readback and gzip validation.

Recorded command/input/tool observations:

- `v-list-predicates-2d3e88d-20261006/composed-default/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56754d4f54-nzt58) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Tue Oct  6 22:22:06 UTC 2026
- `v-list-predicates-2d3e88d-20261006/composed-default/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56754d4f54-nzt58) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Tue Oct  6 22:22:06 UTC 2026
- `v-list-predicates-2d3e88d-20261006/composed-focused/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56754d4f54-nzt58) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Tue Oct  6 22:22:06 UTC 2026

Observed results (source statements, including failed attempts):

- `v-list-predicates-2d3e88d-20261006/artifacts/compiler/cohort.tsv`: counts.first_failure.=1012
- `v-list-predicates-2d3e88d-20261006/artifacts/compiler/cohort.tsv`: outcomes[0].first_failure=
- `v-list-predicates-2d3e88d-20261006/artifacts/compiler/canonical.json`: count=1012
- `v-list-predicates-2d3e88d-20261006/artifacts/compiler/cohort.tsv`: rows=1012
- `v-list-predicates-2d3e88d-20261006.tar.gz:artifact-counts`: member_bytes=303118467
- `v-list-predicates-2d3e88d-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=18
- `v-list-predicates-2d3e88d-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=6

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 671 regular files and read 250 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-list-predicates-2d3e88d-20261006/artifacts/context-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-list-predicates-2d3e88d-20261006.tar.gz.001.csv](v-list-predicates-2d3e88d-20261006.tar.gz.001.csv), [v-list-predicates-2d3e88d-20261006.tar.gz.002.csv](v-list-predicates-2d3e88d-20261006.tar.gz.002.csv), [v-list-predicates-2d3e88d-20261006.tar.gz.003.csv](v-list-predicates-2d3e88d-20261006.tar.gz.003.csv), [v-list-predicates-2d3e88d-20261006.tar.gz.004.csv](v-list-predicates-2d3e88d-20261006.tar.gz.004.csv), [v-list-predicates-2d3e88d-20261006.tar.gz.005.csv](v-list-predicates-2d3e88d-20261006.tar.gz.005.csv), [v-list-predicates-2d3e88d-20261006.tar.gz.006.csv](v-list-predicates-2d3e88d-20261006.tar.gz.006.csv).
