# sc-core-code-producers-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-core-code-producers-20261010.tar.gz`. Run date 2026-10-10 (name); workstream SC; stored allocation 16,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/sc-static-calls/STATUS.md](../../archive/experiments/sc-static-calls/STATUS.md):

> Raw: `results/sc-core-code-producers-20261010.tar.gz` (`probe.cpp`, build
> logs, `command.json`, `stores.jsonl`, `checks.json`);
> CSV. No product change. WK 035509's new
> source reports are available; its admission results remain pending.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-core-code-producers-20261010/build.log`: results/sc-core-code-producers-20261010/probe.cpp:43:26: error: member access into incomplete type 'llvm::Module'
- `sc-core-code-producers-20261010/build.log`: /usr/bin/../lib/gcc/x86_64-linux-gnu/13/../../../../include/c++/13/bits/unique_ptr.h:97:16: error: invalid application of 'sizeof' to an incomplete type 'llvm::Module'
- `sc-core-code-producers-20261010.tar.gz:artifact-counts`: regular_files=8
- `sc-core-code-producers-20261010.tar.gz:artifact-counts`: member_bytes=74815

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 8 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [sc-core-code-producers-20261010.tar.gz.001.csv](sc-core-code-producers-20261010.tar.gz.001.csv).
