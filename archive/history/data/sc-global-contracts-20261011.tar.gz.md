# sc-global-contracts-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-global-contracts-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc global contracts 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `results/sc-global-contracts-20261011/commands.txt`: Host builds: clang++ -O0 -Iresults/sc-global-contracts-20261011/source/kernel/tools/lib source/tools/componentizer/whole_kernel/<reader>.cpp -o <reader> $(llvm-config --cxxflags --ldflags --libs core irreader bitwriter transformutils ipo mc mcparser x86) -l:libbpf.so.1 -lelf -lz
- `results/sc-global-contracts-20261011/commands.txt`: Paired selection: <reader> --input=.build/wk-whole-kernel/20261011T045218Z/prepared/linked.bc --out=<own selected output> --select-function=__schedule,hrtimer_start_range_ns,ktime_get_with_offset
- `results/sc-global-contracts-20261011/commands.txt`: Readback: selection-readback-final <selected unit.bc> <selected function>

Observed results (source statements, including failed attempts):

- `results/sc-global-contracts-20261011/baseline-extraction.log`: .build/sc-core-call-fields-20261011/baseline-units: .build/wk-whole-kernel/20261011T020934Z/prepared/linked.bc: error: Could not open input file: No such file or directory
- `results/sc-global-contracts-20261011/baseline-context.log`: AssertionError: b'!ebpfos.percpu.symbol'
- `results/sc-global-contracts-20261011/candidate-after-cleanup-lazy.log`: selected PASS
- `results/sc-global-contracts-20261011/candidate-after-cleanup-lazy.log`: shard PASS
- `results/sc-global-contracts-20261011/candidate-after-cleanup-context.log`: PASS: observed unused-kind miss, stable unit bytes, retained changed metadata, identical full IR and BPF ELF
- `results/sc-global-contracts-20261011/final-4337.jsonl`: source_lines.407.pass=true
- `results/sc-global-contracts-20261011/final-6410.jsonl`: source_lines.76.pass=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 927 regular files and read 50 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- .build/sc-core-call-fields-20261011/candidate-final/functions-0.tsv: scalar small_rows[0][2] too large for a key-data record
- .build/sc-core-call-fields-20261011/candidate-final/functions-0.tsv: scalar small_rows[1][2] too large for a key-data record
- .build/sc-core-call-fields-20261011/units/functions-0.tsv: scalar small_rows[0][2] too large for a key-data record
- .build/sc-core-call-fields-20261011/units/functions-0.tsv: scalar small_rows[1][2] too large for a key-data record
- .build/sc-core-call-fields-20261011/candidate-new/functions-0.tsv: scalar small_rows[0][2] too large for a key-data record
- .build/sc-core-call-fields-20261011/candidate-new/functions-0.tsv: scalar small_rows[1][2] too large for a key-data record
- .build/sc-core-call-fields-20261011/baseline-new/functions-0.tsv: scalar small_rows[0][2] too large for a key-data record
- .build/sc-core-call-fields-20261011/baseline-new/functions-0.tsv: scalar small_rows[1][2] too large for a key-data record

CSV extracts: [sc-global-contracts-20261011.tar.gz.001.csv](sc-global-contracts-20261011.tar.gz.001.csv), [sc-global-contracts-20261011.tar.gz.002.csv](sc-global-contracts-20261011.tar.gz.002.csv), [sc-global-contracts-20261011.tar.gz.003.csv](sc-global-contracts-20261011.tar.gz.003.csv).
