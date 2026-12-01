# px3-rcu-parent-reload-20261010-01

Recorded 2026-10-10 from `results/px3-rcu-parent-reload-20261010-01`. Run date 2026-10-10 (name); workstream PX3; stored allocation 30,433,280 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/rcu-parent-reload/README.md](../../../experiments/proto/archive/native-abi/rcu-parent-reload/README.md):

> Raw: results/px3-rcu-parent-reload-20261010-01/.
> Compressed console, guest kernel log, module, disassembly, configuration and
> source-header archive are retained alongside exact build/KVM commands.
> measurements.csv is the adjacent 258-row, 34,637-byte
> extract: 256 cases, one result and one guest exit. This README analyzes that
> one run; no failed run directories were created. Raw remains retained.

Recorded command/input/tool observations:

- `px3-rcu-parent-reload-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-rcu-parent-reload-20261010-01/build.log.gz`: /* all clang versions usable with the kernel support KASAN ABI version 5 */
- `px3-rcu-parent-reload-20261010-01/build.log.gz`: /* Used for emulating ABI behavior of previous Linux versions: */

Observed results (source statements, including failed attempts):

- `px3-rcu-parent-reload-20261010-01/build.log.gz`: echo "error: $< has been modified." >&2; \
- `px3-rcu-parent-reload-20261010-01/build.log.gz`: $(if $(abs_output),,$(error failed to create output directory "$(output)"))
- `px3-rcu-parent-reload-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-rcu-parent-reload-20261010-01/build.log.gz`: $(error GNU Make >= 4.0 is required. Your Make version is $(MAKE_VERSION))
- `px3-rcu-parent-reload-20261010-01/build.log.gz`: #        - Otherwise, count it as a mismatch.
- `px3-rcu-parent-reload-20261010-01:artifact-counts`: regular_files=11
- `px3-rcu-parent-reload-20261010-01:artifact-counts`: member_bytes=30398782

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 11 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-rcu-parent-reload-20261010-01.001.csv](px3-rcu-parent-reload-20261010-01.001.csv), [px3-rcu-parent-reload-20261010-01.002.csv](px3-rcu-parent-reload-20261010-01.002.csv), [px3-rcu-parent-reload-20261010-01.003.csv](px3-rcu-parent-reload-20261010-01.003.csv).
