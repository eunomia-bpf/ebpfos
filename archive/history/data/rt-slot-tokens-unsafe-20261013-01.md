# rt-slot-tokens-unsafe-20261013-01

Recorded 2026-10-10 from `results/rt-slot-tokens-unsafe-20261013-01`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/README.md](../../archive/experiments/rt-component-runtime/README.md):

> ```sh
> python3 archive/experiments/rt-component-runtime/run_entry_set.py --unsafe-slot-tokens \
>   --kernel-build .build/p-native-source-prototypes-20261013/image \
>   --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a --out results/NEW-COUNTEREXAMPLE
> python3 archive/experiments/rt-component-runtime/run_entry_set.py --slot-tokens --racing-claims \
>   --kernel-build .build/p-native-source-prototypes-20261013/image \
>   --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a --out results/NEW-RUN
> python3 archive/experiments/rt-component-runtime/run_entry_set.py --concurrent --runtime-handover \
>   --kernel-build .build/p-native-source-prototypes-20261013/image \
>   --libbpf .build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a --out results/NEW-REGRESSION
> python3 archive/experiments/rt-component-runtime/extract_entry_set_concurrent.py \
>   --run results/NEW-RUN --regression results/NEW-REGRESSION \
>   --baseline results/rt-percpu-runtime-20261013-03 \
>   --state-baseline results/rt-racing-claims-20261013-02 \
>   --slot-counterexample results/NEW-COUNTEREXAMPLE \
>   --attempts results/rt-slot-tokens-unsafe-20261013-01 --prefix slot-tokens
> ```

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-slot-tokens-unsafe-20261013-01/build-link.log.gz`: clang++-18: error: no such file or directory: '/workspaces/repository/.build/u-cpu-image-172/source/tools/lib/bpf/libbpf.a'
- `rt-slot-tokens-unsafe-20261013-01/orchestration.log.gz`: RuntimeError: build-link: clang++-18: error: no such file or directory: '/workspaces/repository/.build/u-cpu-image-172/source/tools/lib/bpf/libbpf.a'
- `rt-slot-tokens-unsafe-20261013-01/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-slot-tokens-unsafe-20261013-01/failure.log.gz`: RuntimeError: build-link: clang++-18: error: no such file or directory: '/workspaces/repository/.build/u-cpu-image-172/source/tools/lib/bpf/libbpf.a'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 58 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-slot-tokens-unsafe-20261013-01.001.csv](rt-slot-tokens-unsafe-20261013-01.001.csv).
