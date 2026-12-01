# proto-latch-tree-nmi-reader-20261011.tar.gz

Recorded 2026-10-10 from `results/proto-latch-tree-nmi-reader-20261011.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/latch-tree-nmi-reader/README.md](../../../experiments/proto/archive/native-abi/latch-tree-nmi-reader/README.md):

> **Raw.** results/proto-latch-tree-nmi-reader-20261011/; compressed inputs,
> failed host build, native module, KVM log/archive and scratch archive remain.
> Analysis and seven adjacent CSVs retain the measured data.
> Reproduce with python3 experiments/proto/archive/native-abi/latch-tree-nmi-reader/run.py --out
> results/another-latch-run, followed by extract.py with the same output path.

Recorded command/input/tool observations:

- `proto-latch-tree-nmi-reader-20261011/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-latch-tree-nmi-reader-20261011/lesson-planned.md.gz`: An RCU reader that retries a sequence can fail to make progress if the publication writer can be preempted in the wrong context. Locking assumptions must hold for the configured Linux execution model.
- `proto-latch-tree-nmi-reader-20261011/lesson-planned.md.gz`: CSVs. The selected cached WK `bpf_ksym_find` remains rejected for an infinite
- `proto-latch-tree-nmi-reader-20261011/lesson-planned.md.gz`: The [July 27 parent-filter implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-namei-ext-global-parent-fast-path-implementation.md) records independent review correcting a PREEMPT_RT sequence-counter issue. The [design](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-namei-ext-global-parent-fast-path-design.md) uses a raw spinlock and associated sequence counter only around counter, hash and scope-pointer publication; allocation, path-reference changes and RCU waits remain outside. Kernel `8fd1fb52fa8d91519424285ec9d24b26314c2cfc` passed the recorded KVM Phase 1 and semanti
- `proto-latch-tree-nmi-reader-20261011/lesson-planned.md.gz`: and withhold the result until validation. A 24-byte native cursor retains
- `proto-latch-tree-nmi-reader-20261011/analysis.md.gz`: No unbounded wrong wait is executed. The writer cannot advance on this
- `proto-latch-tree-nmi-reader-20261011/analysis.md.gz`: separately verified BPF function still needs valid typed pointer and field
- `proto-latch-tree-nmi-reader-20261011/analysis.md.gz`: ## Failed host attempt and retained evidence

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 52 regular files and read 31 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-latch-tree-nmi-reader-20261011/publication-files.json.gz: scalar experiments/proto/archive/native-abi/latch-tree-nmi-reader/nmi.csv too large for a key-data record

CSV extracts: [proto-latch-tree-nmi-reader-20261011.tar.gz.001.csv](proto-latch-tree-nmi-reader-20261011.tar.gz.001.csv).
