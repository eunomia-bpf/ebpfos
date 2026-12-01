# sc-uniform-pointer-unions-20261014

Recorded 2026-10-10 from `results/sc-uniform-pointer-unions-20261014`. Run date 2026-10-14 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/UNIFORM-POINTER-UNIONS-20261014.md](../../archive/experiments/sc-static-calls/UNIFORM-POINTER-UNIONS-20261014.md):

> All functions, sites and control verdicts.
> Coherent compiler base `aa9e169951f0`, LLVM 18.1.3; prepared WK blob
> `4ba598f642f2` and canonical BTF read in place. No new KVM or whole-image run.
> Compressed sources, commands, paired outputs and failures:
> `results/sc-uniform-pointer-unions-20261014/evidence.tar.gz`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-uniform-pointer-unions-20261014/summary.json.gz`: baseline_control_failure=LLVM ERROR: uniform pointer union: same nominal pointee
- `sc-uniform-pointer-unions-20261014/comparison.json.gz`: reads.total=2820
- `sc-uniform-pointer-unions-20261014/comparison.json.gz`: writes.total=3380
- `sc-uniform-pointer-unions-20261014/comparison.json.gz`: calls.total=199
- `sc-uniform-pointer-unions-20261014/dependency-audit.json.gz`: baseline.pass_sha256=650add2b98c6514deb0389edc19e2b21e1685328f2aecedf77ba4756ad2cf3f6
- `sc-uniform-pointer-unions-20261014/dependency-audit.json.gz`: candidate.selected_pass=/workspaces/repository/.build/sc-call-read-origins-20261014/candidate/tools/componentizer/static_calls/pass.cpp
- `sc-uniform-pointer-unions-20261014/dependency-audit.json.gz`: candidate.pass_sha256=7113cdaa162bff908086a40108c5faee873a8717d1afcd0f089a35585d1fdcf7

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 12 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-uniform-pointer-unions-20261014.001.csv](sc-uniform-pointer-unions-20261014.001.csv).
