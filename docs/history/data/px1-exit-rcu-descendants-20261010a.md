# px1-exit-rcu-descendants-20261010a

Recorded 2026-10-10 from `results/px1-exit-rcu-descendants-20261010a`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 exit rcu descendants 20261010a. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `px1-exit-rcu-descendants-20261010a/build.log.gz`: probe.c:82:24: error: macro "barrier" passed 1 arguments, but takes just 0
- `px1-exit-rcu-descendants-20261010a/build.log.gz`: probe.c:83:1: error: expected ‘=’, ‘,’, ‘;’, ‘asm’ or ‘__attribute__’ before ‘{’ token
- `px1-exit-rcu-descendants-20261010a/build.log.gz`: /workspaces/repository/kernel/include/linux/compiler.h:85:20: error: expected expression before ‘__asm__’
- `px1-exit-rcu-descendants-20261010a/build.log.gz`: make[1]: *** [/workspaces/repository/kernel/Makefile:248: __sub-make] Error 2
- `px1-exit-rcu-descendants-20261010a/build.log.gz`: make: *** [Makefile:248: __sub-make] Error 2
- `px1-exit-rcu-descendants-20261010a/runner.log.gz`: subprocess.CalledProcessError: Command '['make', '-s', '-C', '/workspaces/repository/kernel', 'O=/workspaces/repository/.build/kvm-test-kernel-x86_64', 'M=/workspaces/repository/results/px1-exit-rcu-descendants-20261010a/px1-nh49s311/module', '-j2', 'modules']' returned non-zero exit status 2.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [px1-exit-rcu-descendants-20261010a.001.csv](px1-exit-rcu-descendants-20261010a.001.csv).
