# sc-tracepoint-sentinels-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-tracepoint-sentinels-20261010.tar.gz`. Run date 2026-10-10 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/effect-prerequisites.md](../../archive/experiments/sc-static-calls/effect-prerequisites.md):

> The four-store check uses canonical IR instructions directly; their numbers
> precede WK's preparation edits. Three sentinel addresses lack a complete
> resolved callback span in the retained source views; a NULL value alone does
> not supply that span. Product code and target sets remain unchanged.
> Four verdicts; raw
> `results/sc-tracepoint-sentinels-20261010.tar.gz`
> (`probe.cpp`, `build.log`, `probe.log`, `command.json`, `compiler.txt`).

Recorded command/input/tool observations:

- `sc-tracepoint-sentinels-20261010/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

The [verdict CSV](../../archive/experiments/sc-static-calls/tracepoint-sentinels-20261010.csv) beside the [experiment analysis](../../archive/experiments/sc-static-calls/effect-prerequisites.md) records the C++ source-analysis probe of `tracepoint_add_func` and `tracepoint_probe_unregister` using the named canonical IR and BTF inputs. NULL callback producers lack resolved source spans, while the data-pointer store resolves. A NULL value alone does not establish a complete callback target set. The build and probe exits are host diagnostics; no product change, verifier admission or KVM execution was performed. The adjacent metadata extract records the actual command, compiler and declared scope.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [sc-tracepoint-sentinels-20261010.tar.gz.001.csv](sc-tracepoint-sentinels-20261010.tar.gz.001.csv).
