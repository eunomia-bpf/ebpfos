# proto-acpi-argument-steps-20261014-extraction.tar.gz

Recorded 2026-10-10 from `results/proto-acpi-argument-steps-20261014-extraction.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/acpi-argument-verified-steps/analysis.md](../../../experiments/proto/archive/loops/acpi-argument-verified-steps/analysis.md):

> - `results/proto-acpi-argument-steps-20261014-01/`: direct canonical reduction
>   stops with a host heap-corruption diagnostic; no selected output is retained
>   or KVM run claimed. Its cause is not attributed to the verifier.
> - `results/proto-acpi-argument-steps-20261014-extraction/`: LLVM extracts one
>   function and its opcode globals; the first extraction leaves referenced
>   names external. The complete extraction retains all 136 dependent globals,
>   then strips debug. No KVM. Canonical IR stays in place.
> - `results/proto-acpi-argument-steps-20261014-02/`: controls build; all 5,064
>   originals pass. Compiled result export exceeds the host's 240-second serial
>   timeout. That incomplete export supplies no completed comparison claim.
> - `results/proto-acpi-argument-steps-20261014-03/`: transport retry stops on a
>   missing Python import before launching QEMU. No KVM.
> - `results/proto-acpi-argument-steps-20261014-04/`: reuses the exact saved
>   controller/objects/native oracle from 02; the serial timeout becomes 600
>   seconds. All 10,128 control comparisons complete, return zero.
> - `results/proto-acpi-argument-steps-20261014-05/`: both bounded objects emit;
>   the frozen transport lacks its framework import path. No KVM.
> - `results/proto-acpi-argument-steps-20261014-06/`: importing the real transport
>   module fixes setup; C++/C sources are unchanged from 05. The saved original
>   native object and 02 oracle are reused; no duplicate native guest. All
>   10,128 bounded-form comparisons complete, return zero.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-acpi-argument-steps-20261014-extraction.tar.gz.001.csv](proto-acpi-argument-steps-20261014-extraction.tar.gz.001.csv).
