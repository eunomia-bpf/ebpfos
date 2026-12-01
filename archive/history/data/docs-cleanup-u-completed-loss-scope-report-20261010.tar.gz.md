# docs-cleanup-u-completed-loss-scope-report-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-u-completed-loss-scope-report-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/STATUS.md](../../archive/experiments/u-imports/STATUS.md):

> Control extract, priority extract, each <18 KB: canonical -524 test-run failure/later five valid-task outputs retained. Raw archives/control recipes, initial BTF/serial failures and incomplete init_rt_rq execution remain in full history. Those prior raw summaries remain retained. The rejected typed-store build is removed after its evidence is pushed.
>
> Cleanup audit; CSV.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: | Call-scoped lifetimes for compiler-owned scalar packets | **Pending WK.** Restores compilation: `show_stat` (33 packets, **384-byte** stack) and `event_trace_init_fields` (11, **80-byte**, 221 instructions). `perf_event_ksymbol` and `bpf_is_state_visited` still fail stack limits; follow-ups ended. | **256/256** generic mixed-width, sequential/nested-call outputs match separate four-vCPU native/BPF KVM; old pass fails the stack limit. Original-body execution unmeasured. |
- `original-report.md`: | Typed-object memory model | **0; candidate rejected as unsafe.** Allowed pointer field also admits scalar `7`; no new write/provenance contracts or current-task-only binding. | **64/64** valid `device_is_bound` outputs and **5/5** current-task KOperation + original inlined `task_prio` outputs match separate guests. Writes load-only; global BTF ambiguity remains open. [Combined verdicts](../../docs/idioms/kernel-writes.md). |
- `original-report.md`: `001808Z`: **13,851 compiled / 2,813 own-body admitted / 2,605 closure-complete**
- `original-report.md`: of 20,965. Compared with `212020Z`: -42 compiled, -16 admitted (37 gained,
- `original-report.md`: | Rule | Functions newly admitted | Differential test |
- `cleanup-counts.csv`: rows=5
- `docs-cleanup-u-completed-loss-scope-report-20261010.tar.gz:artifact-counts`: regular_files=5
- `docs-cleanup-u-completed-loss-scope-report-20261010.tar.gz:artifact-counts`: member_bytes=13928

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [docs-cleanup-u-completed-loss-scope-report-20261010.tar.gz.001.csv](docs-cleanup-u-completed-loss-scope-report-20261010.tar.gz.001.csv).
