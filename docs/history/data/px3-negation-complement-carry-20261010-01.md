# px3-negation-complement-carry-20261010-01

Recorded 2026-10-10 from `results/px3-negation-complement-carry-20261010-01`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/negation-complement-carry/README.md](../../../experiments/proto/negation-complement-carry/README.md):

> **Evidence.** This README analyzes both retained runs:
> `results/px3-negation-complement-carry-20261010-01/` is a host build diagnostic:
> my source edit retained an obsolete macro body and GCC rejected it before
> KVM. Its CSV contains 18 compiler notices and one build error; compressed
> original source, runner, build inputs/log and audit remain available.
> `results/px3-negation-complement-carry-20261010-02/` contains the completed
> KVM execution. Initial CSV extraction omitted four literal setup fields
> from its schema and failed after the guest passed. The corrected runner
> re-extracted the original archive without another guest. Its original
> runner and exact extraction notice are compressed, and the notice is in
> the CSV. Module/disassembly, console/archive, commands, configuration,
> compiler facts and independent audit are retained as compressed raw.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `px3-negation-complement-carry-20261010-01/build.log.gz`: probe.c:58:9: error: ‘kind’ undeclared (first use in this function)
- `px3-negation-complement-carry-20261010-01/build.log.gz`: probe.c:58:15: error: implicit declaration of function ‘UPDATE’ [-Werror=implicit-function-declaration]
- `px3-negation-complement-carry-20261010-01/build.log.gz`: probe.c:58:29: error: ‘suffix’ undeclared (first use in this function)
- `px3-negation-complement-carry-20261010-01/build.log.gz`: make[2]: *** [/workspaces/repository/results/px3-negation-complement-carry-20261010-01/build-0195bvin/source/Makefile:2165: .] Error 2
- `px3-negation-complement-carry-20261010-01/build.log.gz`: make[1]: *** [/workspaces/repository/results/px3-negation-complement-carry-20261010-01/build-0195bvin/source/Makefile:248: __sub-make] Error 2
- `px3-negation-complement-carry-20261010-01/build.log.gz`: make: *** [Makefile:248: __sub-make] Error 2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-negation-complement-carry-20261010-01.001.csv](px3-negation-complement-carry-20261010-01.001.csv).
