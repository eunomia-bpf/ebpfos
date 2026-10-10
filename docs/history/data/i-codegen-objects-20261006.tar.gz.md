# i-codegen-objects-20261006.tar.gz

Recorded 2026-10-10 from `results/i-codegen-objects-20261006.tar.gz`. Run date 2026-10-06 (name); lane I; stored allocation 212,631,552 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> Full build and load verdicts, all joined transitions, host regressions,
> actual configuration/tool hashes, source/default patch, native identities,
> wide fallback bindings and raw/decoded KVM console are compressed in
> `results/i-codegen-20261006.tar.gz` (**35,634 hash-verified files /17,509,686
> compressed bytes**). All **814** exact objects are separately compressed in
> `results/i-codegen-objects-20261006.tar.gz` (**212,624,459 bytes**), with their
> SHA256 table in the diagnostic archive. No native image or large IR is copied
> to results. Completed input units are removed during compilation; the owned
> build and unpacked results are removed after archive verification. Borrowed
> canonical and M2 assets are untouched.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 814 regular files and read 0 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [i-codegen-objects-20261006.tar.gz.001.csv](i-codegen-objects-20261006.tar.gz.001.csv).
