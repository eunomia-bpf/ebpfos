# u-cut-direct-pairs-20261006.tar.gz

Recorded 2026-10-10 from `results/u-cut-direct-pairs-20261006.tar.gz`. Run date 2026-10-06 (name); workstream U; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/EFFECT-BTF-RECONCILIATION.md](../../archive/experiments/u-imports/EFFECT-BTF-RECONCILIATION.md):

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

Observed results (source statements, including failed attempts):

- `u-cut-direct-pairs-20261006.tar.gz:artifact-counts`: regular_files=5
- `u-cut-direct-pairs-20261006.tar.gz:artifact-counts`: member_bytes=700

The extract contains 8 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-cut-direct-pairs-20261006.tar.gz.001.csv](u-cut-direct-pairs-20261006.tar.gz.001.csv).
