# v-array-offsets-20261010

Recorded 2026-10-10 from `results/v-array-offsets-20261010`. Run date 2026-10-10 (name); workstream V; stored allocation 6,893,568 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/v-verifier/FIXED-ARRAY-BOUNDS-20261010.md](../../../experiments/v-verifier/FIXED-ARRAY-BOUNDS-20261010.md):

> CSV extract. Raw:
> `results/v-array-offsets-20261010/`, archived as
> `results/v-array-offsets-20261010.tar.gz`. Only these two Linux functions ran
> through WK's normal compiler stages and required assembly checks; no Linux
> load loop or whole-image round. The completed WK table remains
> `wk-20261010T035509Z`: the cache body rejects for an unbounded signed offset;
> `open_softirq` stops at its callback prototype, addressed by the preceding
> code-value ABI rule. This change addresses its remaining access index.
> The preceding scalar regression repair still awaits WK's next admission delta.

Recorded command/input/tool observations:

- Inspection scope: `raw absent at inspection; no output reconstructed`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. No raw log was read for this scope record; its CSV row describes the inspection limit. They preserve key observations rather than large raw logs.

Key-data format revision: 2.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [v-array-offsets-20261010.001.csv](v-array-offsets-20261010.001.csv).
