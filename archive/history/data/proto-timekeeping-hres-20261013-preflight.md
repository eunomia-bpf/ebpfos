# proto-timekeeping-hres-20261013-preflight

Recorded 2026-10-10 from `results/proto-timekeeping-hres-20261013-preflight`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/timekeeping-hres-verified-steps/README.md](../../../experiments/proto/archive/loops/timekeeping-hres-verified-steps/README.md):

> **Evidence and scope.** Analysis cites compressed
> `results/proto-timekeeping-hres-20261013-preflight/`, `-01/`, and `-02/`.
> The first C++ build fails before KVM; the corrected pair completes without
> kernel warnings. Guest image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
> GCC 13.3.0/binutils 2.42, SHA256
> `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
> This diagnostic image differs from WK's L1 image; stock verifier/JIT semantics
> and limits are unchanged. Checked private field readers leave live pointer
> authority, clocksource lifetime, ordering and compiled runtime re-entry open.
> No product change, new KOperation, whole-image run or admission gain.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-timekeeping-hres-20261013-preflight.001.csv](proto-timekeeping-hres-20261013-preflight.001.csv).
