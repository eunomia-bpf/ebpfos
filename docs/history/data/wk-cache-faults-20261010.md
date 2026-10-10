# wk-cache-faults-20261010

Recorded 2026-10-10 from `results/wk-cache-faults-20261010`. Run date 2026-10-10 (name); lane WK; stored allocation 73,728 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-wk-cache-controls.md](../../../docs/history/2026-10-10-wk-cache-controls.md):

> `results/wk-cache-faults-20261010/` retains the invalid bytes, observation,
> actual repair source and host regression logs. Restoring the old driver
> record produced identical SHA256 bytes with mode 0755 and successfully ran
> `--help` without a compiler call. The frozen `putname` control executed only
> its types stage, reused the other stages, and compiled in 1.958 seconds.
> The repaired compile checkpoint has 21,322 rows and 14,077 emitted bodies;
> all admission fields remain unmeasured. The compressed
> `wk-20261010T033216Z/compile-checkpoint.jsonl.gz` preserves every row.
> After this analysis and extract were pushed in `dcc9204f`, compaction retained
> the compiler logs and rows in gzip-member ZIPs, then discarded the abandoned
> trial's generated objects, units and build scratch. The cleanup removed
> 2,670,581,665 bytes of object/unit payload; the checkpoint is 1,216,795
> compressed bytes. Its control and result are
> `results/wk-cache-faults-20261010/compact-interrupted.py.gz` and
> `interrupted-compaction.json.gz`. The 329.414-second operational clock includes
> waiting for evidence publication; it is not incremental compilation timing.
> This is diagnostic compilation, not admission.

Recorded command/input/tool observations:

- Link target: `WK raw excluded from inspection and cleanup; use its committed lane report` (target bytes were not followed).

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Key-data format revision: 2.

Reader inspection version: 1.

Extraction limitations; raw is retained for further review:

- No regular raw files available in this entry; link targets were not followed.

CSV extracts: [wk-cache-faults-20261010.001.csv](wk-cache-faults-20261010.001.csv).
