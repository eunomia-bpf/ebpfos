# px3-syscall-user-strings-20261010-01

Recorded 2026-10-10 from `results/px3-syscall-user-strings-20261010-01`. Run date 2026-10-10 (name); workstream PX3; stored allocation 2,433,024 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/syscall-user-strings/README.md](../../../experiments/proto/archive/native-abi/syscall-user-strings/README.md):

> Inputs: sixteen resident NUL positions, a resident unterminated buffer, NULL,
> PROT_NONE, an unmapped page, every 1–15-byte readable prefix before an unmapped
> page with and without a final NUL, and an untouched anonymous page reset with
> MADV_DONTNEED. `mincore` samples that last page before and after the read.
> The readable bytes are `0x61`, except for the controlled NUL. Object loading
> finishes before creating the unmapped boundary, avoiding loader reuse of the
> hole. No synthetic entry or direct invocation of JIT text.
>
> Result: `results/px3-syscall-user-strings-20261010-01/` completes **153 cases**,
> 51 per reader, with zero unexpected failures.
>
> | Input | Native / BPF string | BPF fixed-length |
> |---|---|---|
> | Resident NUL at index n, 0…15 | Return n+1; matching sixteen-byte buffers | Return 0; reads all sixteen source bytes |
> | Sixteen resident non-NUL bytes | Return 16; replace destination byte 15 with NUL | Return 0; retains all sixteen non-NUL bytes |
> | p readable bytes, last is NUL, p=1…15 | Return p; succeeds before the unmapped page | EFAULT; clear sixteen bytes |
> | p readable non-NUL bytes, p=1…15 | EFAULT: native retains p bytes; BPF clears sixteen | EFAULT; clear sixteen bytes |
> | NULL / PROT_NONE / unmapped | EFAULT: native destination unchanged; BPF clears sixteen | EFAULT; clear sixteen bytes |
> | Untouched valid RW page | Same failure; remains nonresident | Same failure and residency |

Recorded command/input/tool observations:

- `px3-syscall-user-strings-20261010-01/build.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !7, splitDebugInlining: false, nameTableKind: None)
- `px3-syscall-user-strings-20261010-01/build.log.gz`: !60 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `px3-syscall-user-strings-20261010-01/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `px3-syscall-user-strings-20261010-01/build.log.gz`: 00000000000003aa:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-syscall-user-strings-20261010-01/native-disassembly.log.gz`: 00000000000003aa:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-syscall-user-strings-20261010-01/measurements.csv`: rows=164
- `px3-syscall-user-strings-20261010-01/native/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-syscall-user-strings-20261010-01:artifact-counts`: regular_files=20
- `px3-syscall-user-strings-20261010-01:artifact-counts`: member_bytes=2377513

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 20 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-syscall-user-strings-20261010-01/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-syscall-user-strings-20261010-01.001.csv](px3-syscall-user-strings-20261010-01.001.csv).
