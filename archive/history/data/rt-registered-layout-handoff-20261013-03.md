# rt-registered-layout-handoff-20261013-03

Recorded 2026-10-10 from `results/rt-registered-layout-handoff-20261013-03`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/registered-handoff-analysis.md](../../archive/experiments/rt-component-runtime/registered-handoff-analysis.md):

> Host attempts `results/rt-registered-layout-handoff-20261013-02/` and
> `results/rt-registered-layout-handoff-20261013-03/` stop during preparation:
> the shared `.build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a` had disappeared.
> Neither runs a guest. Final runs use the remaining archive in place at
> `.build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a`.
> Its different identity is recorded; these attempts are not verifier failures.
> The original default-library pairs remain separate controls.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-registered-layout-handoff-20261013-03/build-link.log.gz`: clang++-18: error: no such file or directory: '/workspaces/repository/.build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a'
- `rt-registered-layout-handoff-20261013-03/orchestration.log.gz`: RuntimeError: build-link: clang++-18: error: no such file or directory: '/workspaces/repository/.build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a'
- `rt-registered-layout-handoff-20261013-03/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-registered-layout-handoff-20261013-03/publication.json.gz`: runtime_status_row_matches_head_and_index=true
- `rt-registered-layout-handoff-20261013-03/failure.log.gz`: RuntimeError: build-link: clang++-18: error: no such file or directory: '/workspaces/repository/.build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 63 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-registered-layout-handoff-20261013-03.001.csv](rt-registered-layout-handoff-20261013-03.001.csv).
