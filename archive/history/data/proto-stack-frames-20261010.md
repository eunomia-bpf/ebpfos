# proto-stack-frames-20261010

Recorded 2026-10-10 from `results/proto-stack-frames-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 1,925,120 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/performance/stack-frames/README.md](../../../experiments/proto/archive/performance/stack-frames/README.md):

> Three tiny load-only controls were emitted with the same diagnostic option
> and offered to the unchanged canonical stock `2d3e88d9f` verifier in KVM:
> 512 bytes loads; 520 rejects `invalid write to stack R10 off=-520 size=1`;
> 1,024 rejects the same at −1,024. None was executed. Ordinary LLVM also
> rejects the 512-byte control. What it teaches: LLVM's diagnostic is not itself
> a count of frames strictly above the kernel limit. A boundary diagnostic and
> a genuinely oversized frame need separate reporting; allocating elsewhere is
> not justified merely by the backend's generic advice. The verifier still
> rejects visible oversized accesses, regardless of LLVM's emission setting.
>
> Raw: `results/proto-stack-frames-20261010/`: compressed WK candidate table,
> compiler logs, diagnostic objects, decoded stack-size metadata, rows,
> `default-limit512.log.gz`, and `kvm/limits.tar.gz` plus serial and stock verdicts.
>
> ```sh
> python3 experiments/proto/archive/performance/stack-frames/run.py \
>   --compiler .build/wk-whole-kernel/20261010T001808Z \
>   --inventory results/wk-20261010T001808Z/functions.tsv.gz \
>   --out results/proto-stack-frames-repeat
> ```

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-stack-frames-20261010/default-limit512.log.gz`: experiments/proto/archive/performance/stack-frames/limit.c:2:50: error: Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `proto-stack-frames-20261010/default-limit512.log.gz`: experiments/proto/archive/performance/stack-frames/limit.c:4:11: error: Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `proto-stack-frames-20261010/wk-overflows.json.gz`: total=20965
- `proto-stack-frames-20261010/wk-overflows.json.gz`: rows[0].admitted=false
- `proto-stack-frames-20261010/wk-overflows.json.gz`: rows[0].own_body_admitted=false
- `proto-stack-frames-20261010:artifact-counts`: regular_files=169
- `proto-stack-frames-20261010:artifact-counts`: member_bytes=1240022

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 169 regular files and read 22 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [proto-stack-frames-20261010.001.csv](proto-stack-frames-20261010.001.csv).
