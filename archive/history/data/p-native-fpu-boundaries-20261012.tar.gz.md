# p-native-fpu-boundaries-20261012.tar.gz

Recorded 2026-10-10 from `results/p-native-fpu-boundaries-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-fpu-boundaries-20261012.md](../../../experiments/p-asm-files/native-fpu-boundaries-20261012.md):

> # Native FPU boundaries
>
> Raw: `results/p-native-fpu-boundaries-20261012/` (compressed diagnostics).
> Key CSV.
>
> | Rule / original native boundary | Functions newly admitted | Differential test |
> |---|---:|---|
> | Task-state save / restore: `save_fpregs_to_fpstate`, `restore_fpregs_from_fpstate` | 0 claimed | Pending SC/WK; two-image BTF signature readback only |
> | Kernel FPU ownership: `kernel_fpu_begin_mask`, paired `kernel_fpu_end` | 0 claimed | Pending SC/WK; source phase/IRQ requirements retained |
> | Independent supervisor state: `xsaves`, `xrstors` | 0 claimed | Pending SC/WK; initialized dynamic extent and independent mask required |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 11 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-fpu-boundaries-20261012.tar.gz.001.csv](p-native-fpu-boundaries-20261012.tar.gz.001.csv).
