# u-cut-direct-pairs-20261006.tar.gz

Recorded 2026-10-10 from `results/u-cut-direct-pairs-20261006.tar.gz`. Run date 2026-10-06 (name); lane U; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/EFFECT-BTF-RECONCILIATION.md](../../../experiments/u-imports/EFFECT-BTF-RECONCILIATION.md):

> The split encodes each cut native call as an exact-address `inttoptr` call
> with a `direct-native` target record. The initial context pass recognized
> only a named declaration call, so it missed this cut form. It now checks the
> recorded name and debug prototype against the declaration, and the call
> address against the matching-image linker map before replacing a paired
> lock/unlock. On the extracted `list_lru_del` unit, the old pass emitted zero
> wrapper calls and the corrected pass emitted both acquire and release calls;
> changing the lock address by one byte left both native calls untouched. This
> is a host LLVM check, not stock admission. Raw symbol tables and image hash:
> `results/u-cut-direct-pairs-20261006.tar.gz`. A same-image corrected cohort
> run is in `results/u-tagged-fixed-20261006/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-cut-direct-pairs-20261006.tar.gz.001.csv](u-cut-direct-pairs-20261006.tar.gz.001.csv).
