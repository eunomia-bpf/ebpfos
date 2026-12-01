# docs-cleanup-interrupt-rcu-pointers-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-interrupt-rcu-pointers-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/interrupt-rcu-pointers/README.md](../../../experiments/proto/archive/native-abi/interrupt-rcu-pointers/README.md):

> **Identity and raw path.** Guest Linux
> `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`, built October 3
> at 23:25:12 UTC with GCC 13.3.0/GNU ld 2.42; native module GCC 13.3.0.
> The running image's existing verifier/JIT and sysfs-mounted BTF are used
> in place. No verifier rule, budget or product path changes.
> Passing evidence: run 03, with
> compressed console, verifier/kernel logs, component objects, exported
> bytecode and exact JIT bytes, plus `summary.json` and the KVM command.
> Run `01` retains an unavailable `bpf_task_acquire` call; run `02` retains
> all 12,288 delivered calls with the mistaken caller-equals-entry depth oracle.
> The public bytecode dump normalizes probe-load modes, so it cannot by itself
> identify exception handling.
>
>
> Full report/reproduction. Cleanup audit; CSV.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `references.txt`: docs/lessons/rcu-pointer-qualifier-after-unlock.md:3:Entry protection, local scope ownership and a saved pointer's verifier qualifier are distinct. A pointer can remain readable after a local unlock yet fail an operation requiring a stronger argument contract. Replacing the saved value with a new load can change Linux semantics. [Prototype](../../../experiments/proto/archive/native-abi/interrupt-rcu-pointers/README.md).
- `original-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `current-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `original-report.md`: BPF v3 components. The module supplies a raw tracepoint, native result oracle
- `cleanup-counts.csv`: rows=5
- `docs-cleanup-interrupt-rcu-pointers-20261010.tar.gz:artifact-counts`: regular_files=7
- `docs-cleanup-interrupt-rcu-pointers-20261010.tar.gz:artifact-counts`: member_bytes=24317

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [docs-cleanup-interrupt-rcu-pointers-20261010.tar.gz.001.csv](docs-cleanup-interrupt-rcu-pointers-20261010.tar.gz.001.csv).
