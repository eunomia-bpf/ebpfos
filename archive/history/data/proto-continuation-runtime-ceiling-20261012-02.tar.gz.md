# proto-continuation-runtime-ceiling-20261012-02.tar.gz

Recorded 2026-10-10 from `results/proto-continuation-runtime-ceiling-20261012-02.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/continuation-runtime-ceiling/README.md](../../../experiments/proto/archive/loops/continuation-runtime-ceiling/README.md):

> Analysis, measurements, execution,
> constant control, dynamic one,
> eight, 32,
> 127, 128,
> guards, Linux controls, interfaces,
> BTF fields, code comparison,
> layout, allocations, attempts.
>
> Compressed raw: `results/proto-continuation-runtime-ceiling-20261012-01/`
> (failed host build) and `results/proto-continuation-runtime-ceiling-20261012-02/`
> (completed guests).
>
> ```sh
> python3 experiments/proto/archive/loops/continuation-runtime-ceiling/run.py --out results/<fresh-run>
> python3 experiments/proto/archive/loops/continuation-runtime-ceiling/extract.py \
>   --raw results/proto-continuation-runtime-ceiling-20261012-02 \
>   --failed results/proto-continuation-runtime-ceiling-20261012-01
> ```

Recorded command/input/tool observations:

- `proto-continuation-runtime-ceiling-20261012-02/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-continuation-runtime-ceiling-20261012-02/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-continuation-runtime-ceiling-20261012-02/ir-1000.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-continuation-runtime-ceiling-20261012-02/compiled/control.log.gz`: libbpf: object '928': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-continuation-runtime-ceiling-20261012-02/compiled/control.log.gz`: libbpf: object '1000': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-continuation-runtime-ceiling-20261012-02/compiled/1001-verifier.log.gz`: processed 2592 insns (limit 1000000) max_states_per_insn 4 total_states 61 peak_states 40 mark_read 0
- `proto-continuation-runtime-ceiling-20261012-02/compiled/1008-verifier.log.gz`: processed 2592 insns (limit 1000000) max_states_per_insn 4 total_states 61 peak_states 40 mark_read 0
- `proto-continuation-runtime-ceiling-20261012-02/compiled/cases.csv.gz`: outcomes[0].status=1
- `proto-continuation-runtime-ceiling-20261012-02/native/kernel.log.gz`: [    1.838547] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-continuation-runtime-ceiling-20261012-02/native/kernel.log.gz`: [    1.852971] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-continuation-runtime-ceiling-20261012-02/native/kernel.log.gz`: [    1.977474] control (73) used greatest stack depth: 13688 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 100 regular files and read 63 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-continuation-runtime-ceiling-20261012-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-continuation-runtime-ceiling-20261012-02.tar.gz.001.csv](proto-continuation-runtime-ceiling-20261012-02.tar.gz.001.csv), [proto-continuation-runtime-ceiling-20261012-02.tar.gz.002.csv](proto-continuation-runtime-ceiling-20261012-02.tar.gz.002.csv), [proto-continuation-runtime-ceiling-20261012-02.tar.gz.003.csv](proto-continuation-runtime-ceiling-20261012-02.tar.gz.003.csv), [proto-continuation-runtime-ceiling-20261012-02.tar.gz.004.csv](proto-continuation-runtime-ceiling-20261012-02.tar.gz.004.csv), [proto-continuation-runtime-ceiling-20261012-02.tar.gz.005.csv](proto-continuation-runtime-ceiling-20261012-02.tar.gz.005.csv).
