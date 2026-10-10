# p-sha-inline-20261010.tar.gz

Recorded 2026-10-10 from `results/p-sha-inline-20261010.tar.gz`. Run date 2026-10-10 (name); lane P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> SHA-NI pressure CSV, raw
> `results/p-sha-inline-20261010.tar.gz` (expanded `results/p-sha-inline-20261010/`):
> only the actual newly lifted caller-qualified body was compiled, using LLVM
> 18.1.3 and frozen WK `132432` stages. The cells trial removes the 128-byte
> allocation after existing bounds/initialization proofs but increases spills;
> inlining removes the 40-byte helper packet but also increases spills. Candidate
> headers, binaries, derived partial inputs, MIR and failed logs are retained.
> No whole-image backend run, new KVM execution or product rule. WK `162136`
> still stops `sized_strscpy` at missing MOV64 exception recovery binding;
> `copy_from_kernel_nofault`/`_prb_read_valid` need U's typed CPU storage. Existing
> matching-L1 MOV64 lowering and its scoped pointer rejection remain below.
> Latest completed replay has no P-owned admission loss; current WK admission
> and closure counts remain pending.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-sha-inline-20261010/cells-report.json`: failure_clusters.indexed local memory access lacks a proved frame bound at pc.2042=1
- `p-sha-inline-20261010/cells-report.json`: functions[0].abi_failure=
- `p-sha-inline-20261010/cells-report.json`: functions[0].decode_failure=
- `p-sha-inline-20261010/key-data.csv`: outcomes[3].verdict=error: unlowered x86 assembly: exception opcode=MOV64rm type=20 data=20 fixup=.text:3; recovery register state requires binding in sized_strscpy at line 1289962
- `p-sha-inline-20261010/key-data.csv`: outcomes[4].verdict=error: unlowered x86 assembly: segmented opcode=MOV64rm; typed CPU/context storage binding required in copy_from_kernel_nofault
- `p-sha-inline-20261010/key-data.csv`: outcomes[5].verdict=error: unlowered x86 assembly: segmented opcode=MOV32rm; typed CPU/context storage binding required in _prb_read_valid at line 2156437681

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 138 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-sha-inline-20261010.tar.gz.001.csv](p-sha-inline-20261010.tar.gz.001.csv).
