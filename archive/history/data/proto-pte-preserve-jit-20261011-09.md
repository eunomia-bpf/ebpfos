# proto-pte-preserve-jit-20261011-09

Recorded 2026-10-10 from `results/proto-pte-preserve-jit-20261011-09`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/pte-preserve-jit/README.md](../../../experiments/proto/archive/native-abi/pte-preserve-jit/README.md):

> The extractor for the published nine attempts is:
>
> ```sh
> python3 experiments/proto/archive/native-abi/pte-preserve-jit/extract.py --raw results/proto-pte-preserve-jit-20261011-09
> ```

Recorded command/input/tool observations:

- `proto-pte-preserve-jit-20261011-09/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-pte-preserve-jit-20261011-09/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct 11 07:25:12 UTC 2026
- `proto-pte-preserve-jit-20261011-09/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct 11 07:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-pte-preserve-jit-20261011-09/published-README.md.gz`: Attempts 01–03 fail to build; 04–08 retain preparation failures. Attempt 09
- `proto-pte-preserve-jit-20261011-09/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `proto-pte-preserve-jit-20261011-09/published-README.md.gz`: Question: can compiled code actually execute an admitted full-width write to
- `proto-pte-preserve-jit-20261011-09/published-README.md.gz`: Result: **1,024 compiled stores**, with zero observed field changes, unexpected
- `proto-pte-preserve-jit-20261011-09/published-README.md.gz`: 255 JIT bytes and 63 processed verifier instructions with the unchanged
- `proto-pte-preserve-jit-20261011-09/compiled/verifier.log.gz`: processed 63 insns (limit 1000000) max_states_per_insn 0 total_states 4 peak_states 4 mark_read 0
- `proto-pte-preserve-jit-20261011-09/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `proto-pte-preserve-jit-20261011-09/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 43 regular files and read 23 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-pte-preserve-jit-20261011-09.001.csv](proto-pte-preserve-jit-20261011-09.001.csv).
