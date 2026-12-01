# docs-cleanup-syscall-user-memory-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-syscall-user-memory-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/syscall-user-memory/README.md](../../../experiments/proto/archive/native-abi/syscall-user-memory/README.md):

> Passing compressed console/verifier/compiler/disassembly logs and summary;
> initial options-initializer warning;
> completed cases with printk-corrupted serial archive.
> Runner suppresses console chatter/checks archive integrity. Image read in place;
> no canonical IR/BTF/image copy; scratch removed/raw compressed; no whole-image batch.
> Full record and command.
> Prefix lesson;
> residency lesson.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: Result: a four-vCPU KVM guest completed 48 cases with zero unexpected failures
- `references.txt`: docs/implementation.md:97:| [Syscall user memory](../../../experiments/proto/archive/native-abi/syscall-user-memory/README.md) | 48 native/BPF cases pass their stated contracts. Both helpers compile to 15 instructions/87 JIT bytes. Seven partial copies retain native prefixes that the BPF helper clears; nofault access fails on a valid nonresident mapping. Scalar dereference and sleeping-helper misuse reject. |
- `original-report.md`: and seven expected native/BPF prefix differences. Both admitted components
- `original-report.md`: | 1–7 readable bytes before `PROT_NONE` | Retained prefix, zero tail, `8-prefix` uncopied | Entire result zero, `-EFAULT` | Entire result zero, `-EFAULT` |
- `docs-cleanup-syscall-user-memory-20261010.tar.gz:artifact-counts`: regular_files=4
- `docs-cleanup-syscall-user-memory-20261010.tar.gz:artifact-counts`: member_bytes=8802

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-syscall-user-memory-20261010.tar.gz.001.csv](docs-cleanup-syscall-user-memory-20261010.tar.gz.001.csv).
