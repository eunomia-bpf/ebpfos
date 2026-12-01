# proto-nofault-copy-verified-steps-20261012-01

Recorded 2026-10-10 from `results/proto-nofault-copy-verified-steps-20261012-01`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto nofault copy verified steps 20261012 01. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-nofault-copy-verified-steps-20261012-01/nofault-shape-1b.log.gz`: LLVM ERROR: Pointer or aggregate still crosses a cut
- `proto-nofault-copy-verified-steps-20261012-01/nofault-shape-1.log.gz`: LLVM ERROR: Pointer or aggregate still crosses a cut
- `proto-nofault-copy-verified-steps-20261012-01/shape-0.log.gz`: {"argv": ["results/proto-nofault-copy-verified-steps-20261012-01/work/shape", "results/proto-nofault-copy-verified-steps-20261012-01/work/clean-0.bc", "28127", "0", "results/proto-nofault-copy-verified-steps-20261012-01/work/step-0.bc"], "rc": 0}
- `proto-nofault-copy-verified-steps-20261012-01/clean-0.log.gz`: {"argv": ["opt-18", "-passes=adce,verify", "results/proto-nofault-copy-verified-steps-20261012-01/work/combined-0.bc", "-o", "results/proto-nofault-copy-verified-steps-20261012-01/work/clean-0.bc"], "rc": 0}
- `proto-nofault-copy-verified-steps-20261012-01/inline-0.log.gz`: {"argv": ["opt-18", "-passes=always-inline,globaldce,verify", "results/proto-nofault-copy-verified-steps-20261012-01/work/step-0.bc", "-o", "results/proto-nofault-copy-verified-steps-20261012-01/work/ready-0.bc"], "rc": 0}
- `proto-nofault-copy-verified-steps-20261012-01/driver-0.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-fshort-wchar", "-O2", "-g", "-DQUANTUM=1", "-emit-llvm", "-c", "experiments/proto/nofault-copy-verified-steps/driver.c", "-o", "results/proto-nofault-copy-verified-steps-20261012-01/work/driver-0.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,082 regular files and read 17 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-nofault-copy-verified-steps-20261012-01.001.csv](proto-nofault-copy-verified-steps-20261012-01.001.csv).
