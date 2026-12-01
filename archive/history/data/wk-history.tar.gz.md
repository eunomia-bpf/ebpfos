# wk-history.tar.gz

Recorded 2026-10-10 from `results/wk-history.tar.gz`. Run date 2026-10-10T02:46:29.226411+00:00 (raw mtime (run date unknown)); workstream WK; stored allocation 483,745,792 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-wk-whole-kernel-rounds.md](../../../docs/history/2026-10-10-wk-whole-kernel-rounds.md):

> The top twenty clusters rank normalized causes alone. Compiler diagnostics and
> M2 candidate sets are breakdowns within a cause, retained in `summary.json.gz`.
> Encoded and legacy body names in prototype and return diagnostics do not split
> a cause; the complete original messages remain in the diagnostic breakdown.
> Inline assembly belongs to P (effect semantics with U), unimplemented LLVM
> opcodes to U, CALLX/8d to SC, and linkage/BTF sizes/pointer provenance to V.
> `subprogram-verdicts.jsonl.gz` retains the observed checks with load IDs.
> After publishing a full per-function table, disposable load objects, compiled
> objects and intermediate units are deleted. Only the latest two completed full
> raw runs remain, whether directories or externally compressed archives.
> Compact tables, graph and summary are preserved for every completed run in
> `results/wk-history/<run>.tar.gz`, including the latest runs, so external raw
> compression cannot erase the next report's delta baseline. Active runs and
> diagnostic controls are excluded from retention.
> Reports also stream these compact archives from `results/wk-history.tar.gz`
> when shared disk cleanup compresses the history directory; no raw logs or
> canonical inputs are unpacked for comparisons.
> The `compile` directory becomes a `.zip` bundle as soon as compilation ends;
> `rows` and `link` are bundled after the full run. Bundles retain unchanged gzip
> members to avoid filesystem block overhead during load preparation. For example,
> `unzip -p results/RUN/compile.zip ID/codegen.gz | gzip -dc` reads a raw diagnostic.
> Reports read either form. Bundles p [context excerpt ends]

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. No raw log was read for this scope record; its CSV row describes the inspection limit. They preserve key observations rather than large raw logs.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-history.tar.gz.001.csv](wk-history.tar.gz.001.csv).
