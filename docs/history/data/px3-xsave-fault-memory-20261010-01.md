# px3-xsave-fault-memory-20261010-01

Recorded 2026-10-10 from `results/px3-xsave-fault-memory-20261010-01`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

Experiment context and CSV data: [experiments/proto/xsave-fault-memory/README.md](../../../experiments/proto/xsave-fault-memory/README.md).

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `px3-xsave-fault-memory-20261010-01/audit-summary.json.gz`: error=CalledProcessError:Command '['make', '-s', '-C', '/workspaces/repository/results/px3-xsave-fault-memory-20261010-01/build-jiv8n6hz/source', 'O=/workspaces/repository/results/px3-xsave-fault-memory-20261010-01/build-jiv8n6hz/prepared', 'M=/workspaces/repository/results/px3-xsave-fault-memory-20261010-01/build-jiv8n6hz/module', '-j2', 'modules']' returned non-zero exit status 2.
- `px3-xsave-fault-memory-20261010-01/build.log.gz`: probe.c:163:32: error: implicit declaration of function ‘vmalloc_to_page’; did you mean ‘vmalloc_huge’? [-Werror=implicit-function-declaration]
- `px3-xsave-fault-memory-20261010-01/build.log.gz`: make[3]: *** [/workspaces/repository/results/px3-xsave-fault-memory-20261010-01/build-jiv8n6hz/source/scripts/Makefile.build:289: probe.o] Error 1
- `px3-xsave-fault-memory-20261010-01/run-failure.log.gz`: Table report recorded in the linked CSV. Reported error: CalledProcessError:Command '['make', '-s', '-C', '/workspaces/repository/results/px3-xsave-fault-memory-20261010-01/build-jiv8n6hz/source', 'O=/workspaces/repository/results/px3-xsave-fault-memory-20261010-01/build-jiv8n6hz/prepared', 'M=/workspaces/repository/results/px3-xsave-fault-memory-20261010-01/build-jiv8n6hz/module', '-j2', 'modules']' returned non-zero exit status 2.
- `px3-xsave-fault-memory-20261010-01/run-failure.log.gz`: result.check_returncode()
- `px3-xsave-fault-memory-20261010-01/run-failure.log.gz`: subprocess.CalledProcessError: Command '['make', '-s', '-C', '/workspaces/repository/results/px3-xsave-fault-memory-20261010-01/build-jiv8n6hz/source', 'O=/workspaces/repository/results/px3-xsave-fault-memory-20261010-01/build-jiv8n6hz/prepared', 'M=/workspaces/repository/results/px3-xsave-fault-memory-20261010-01/build-jiv8n6hz/module', '-j2', 'modules']' returned non-zero exit status 2.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [px3-xsave-fault-memory-20261010-01.001.csv](px3-xsave-fault-memory-20261010-01.001.csv).
