# rt-atomic-branches-20261016-01

Recorded 2026-10-10 from `results/rt-atomic-branches-20261016-01`. Run date 2026-10-16 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt atomic branches 20261016 01. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-atomic-branches-20261016-01/unit-44.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-whole-scheduler-20261016-01/atomic-branches/prepare.so", "-passes=ebpfos-strong-atomic-branches,verify", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/ondemand/units/4165/component/component-final.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/atomic-branches/units/44/component-final.bc"], "rc": 0}
- `rt-atomic-branches-20261016-01/unit-224.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-whole-scheduler-20261016-01/atomic-branches/prepare.so", "-passes=ebpfos-strong-atomic-branches,verify", "/workspaces/repository/results/rt-descriptor-link-20261016-01/artifacts/bit_wait_timeout/component-final.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/atomic-branches/units/224/component-final.bc"], "rc": 0}
- `rt-atomic-branches-20261016-01/unit-227.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-whole-scheduler-20261016-01/atomic-branches/prepare.so", "-passes=ebpfos-strong-atomic-branches,verify", "/workspaces/repository/results/rt-descriptor-link-20261016-01/artifacts/sched_domains_mutex_lock/component-final.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/atomic-branches/units/227/component-final.bc"], "rc": 0}
- `rt-atomic-branches-20261016-01/unit-10.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-whole-scheduler-20261016-01/atomic-branches/prepare.so", "-passes=ebpfos-strong-atomic-branches,verify", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/ondemand/units/4235/component/component-final.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/atomic-branches/units/10/component-final.bc"], "rc": 0}
- `rt-atomic-branches-20261016-01/unit-73.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-whole-scheduler-20261016-01/atomic-branches/prepare.so", "-passes=ebpfos-strong-atomic-branches,verify", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/ondemand/units/4377/component/component-final.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/atomic-branches/units/73/component-final.bc"], "rc": 0}
- `rt-atomic-branches-20261016-01/unit-93.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-whole-scheduler-20261016-01/atomic-branches/prepare.so", "-passes=ebpfos-strong-atomic-branches,verify", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/ondemand/units/4790/component/component-final.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/atomic-branches/units/93/component-final.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 238 regular files and read 238 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-atomic-branches-20261016-01.001.csv](rt-atomic-branches-20261016-01.001.csv).
