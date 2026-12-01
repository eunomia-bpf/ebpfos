# rt-chacha-select-20261014-01

Recorded 2026-10-10 from `results/rt-chacha-select-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/chacha-group-analysis.md](../../archive/experiments/rt-component-runtime/chacha-group-analysis.md):

> - `results/rt-chacha-select-20261014-01/`: two-body prepared selection only.
> - `results/rt-chacha-group-20261014-01/`: host linking correctly refuses
>   ambiguous `chacha_state`. The wrapper omitted Linux's `u32` typedef layer.
>   Matching the original declaration repairs the type description without
>   changing the BTF comparison.
> - `results/rt-chacha-group-20261014-02/`: typed linking passes, then C++ rejects
>   an unqualified struct name hidden by its global declaration. Explicit
>   `struct` tags repair the controller; no guest runs.
> - `results/rt-chacha-group-20261014-03/`: one native-oracle guest attempts its
>   first real BPF load, before source execution. The syscall returns `ENOSPC`
>   with a rotated 16 MiB diagnostic ending in **1,000,001 processed instructions,
>   limit 1,000,000**. The compiler had exposed unrestricted global round-count
>   checks. No differential execution or switch is claimed for this attempt.
> - `results/rt-chacha-group-20261014-04/`: one native guest attempts the first
>   static-context load and reaches the same terminal verifier limit before
>   execution. Emitted IR retains the unchecked second scalar reload. It is
>   repaired by capturing and validating the operation scalar once.
> - `results/rt-chacha-group-20261014-05/`: final caller-context build and separate
>   native/eBPF differential. Final counts and timings are extracted below.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-chacha-select-20261014-01.001.csv](rt-chacha-select-20261014-01.001.csv).
