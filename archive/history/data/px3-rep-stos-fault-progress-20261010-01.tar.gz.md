# px3-rep-stos-fault-progress-20261010-01.tar.gz

Recorded 2026-10-10 from `results/px3-rep-stos-fault-progress-20261010-01.tar.gz`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/rep-stos-fault-progress/README.md](../../../experiments/proto/archive/native-abi/rep-stos-fault-progress/README.md):

> **Evidence and reproduction.** The committed CSV is
> 519 data rows / 159,963 bytes. Raw paths are
> `results/px3-rep-stos-fault-progress-20261010-01/` (incomplete export) and
> `results/px3-rep-stos-fault-progress-20261010-02/` (complete measurements).
> Compressed console, build log, frozen header source, module/disassembly,
> config/compiler facts, commands and audit metadata are retained. Canonical IR,
> BTF and images were neither copied nor modified. No whole-image batch ran.

Recorded command/input/tool observations:

- `px3-rep-stos-fault-progress-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-rep-stos-fault-progress-20261010-01/export-audit.json.gz`: error=EvidenceError:missing LOGS_END; post-run audit rejected incomplete export
- `px3-rep-stos-fault-progress-20261010-01/probe-disassembly.log.gz`: 31c: R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-rep-stos-fault-progress-20261010-01/export-audit.json.gz`: case_totals_established=false
- `px3-rep-stos-fault-progress-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-rep-stos-fault-progress-20261010-01/build.log.gz`: 31c: R_X86_64_PLT32	__stack_chk_fail-0x4

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 12 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [px3-rep-stos-fault-progress-20261010-01.tar.gz.001.csv](px3-rep-stos-fault-progress-20261010-01.tar.gz.001.csv).
