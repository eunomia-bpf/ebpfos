# p-copy-contracts-20261013.tar.gz

Recorded 2026-10-10 from `results/p-copy-contracts-20261013.tar.gz`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/copy-contracts-20261013.md](../../../experiments/p-asm-files/copy-contracts-20261013.md):

> # Queued-image copy contracts
>
> Raw: `results/p-copy-contracts-20261013/` (compressed, retained).
> Key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Prepare existing family controls for one shared load batch | 0 original gains; identical REP object retained | Host preparation: no oracle, runner or guest; durable output survives cleanup |
> | Remove optional internal-map mmap aliases for every component control | 0 original gains; six REP controls reach verification | 11 copy/REP load controls pass on WK's queued image; zero executions |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-copy-contracts-20261013/copy-contracts.serial.log.gz`: libbpf: prog 'native_control': BPF program load failed: -EINVAL
- `p-copy-contracts-20261013/copy-contracts.serial.log.gz`: libbpf: prog 'native_control': failed to load: -EINVAL
- `p-copy-contracts-20261013/rep-contracts.identity.json.gz`: elapsed_seconds=8.573398581705987
- `p-copy-contracts-20261013/copy-contracts.serial.log.gz`: /user_exact.o PASS rc=0 stage=load executed=false
- `p-copy-contracts-20261013/copy-contracts.serial.log.gz`: /user_empty_null.o PASS rc=0 stage=load executed=false
- `p-copy-contracts-20261013/contracts.json.gz`: [6].elf_symbol_read_errors=0
- `p-copy-contracts-20261013/contracts.json.gz`: [7].elf_symbol_read_errors=0
- `p-copy-contracts-20261013/copy-contracts.identity.json.gz`: elapsed_seconds=7.572922975756228

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 112 regular files and read 69 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-copy-contracts-20261013.tar.gz.001.csv](p-copy-contracts-20261013.tar.gz.001.csv).
