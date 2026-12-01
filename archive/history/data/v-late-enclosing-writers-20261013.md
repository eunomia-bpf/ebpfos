# v-late-enclosing-writers-20261013

Recorded 2026-10-10 from `results/v-late-enclosing-writers-20261013`. Run date 2026-10-13 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/LATE-ENCLOSING-WRITERS-20261013.md](../../../experiments/v-verifier/LATE-ENCLOSING-WRITERS-20261013.md):

> The shared record/byte control uses an existing atomic operation, with native
> Linux run separately. Eight globals verify at 560 processed instructions;
> baseline rejects at 68, short map at 67, both before BPF execution. A stack-offset
> control was admitted and intentionally differed in 63/64 cases; it is not a
> short-object rejection because stack storage has no C allocation boundary.
> Initial typedef-mismatched and incomplete MC diagnostics remain in raw.
> LLVM 18.1.3; L1 `11d33b167c3e`, native `b068d04e3e74`; limits unchanged.
> CSV cites compressed raw
> `results/v-late-enclosing-writers-20261013/raw.tar.gz`. WK measures original recovery.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-late-enclosing-writers-20261013.001.csv](v-late-enclosing-writers-20261013.001.csv).
