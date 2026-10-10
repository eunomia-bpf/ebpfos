# u-imports-closed-leaves-strict-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-closed-leaves-strict-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 123,637,760 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/P-CLOSED-LEAF-COMPILE-IN.md](../../../experiments/u-imports/P-CLOSED-LEAF-COMPILE-IN.md):

> Of 287 distinct candidate names, 12 closed C functions were compiled in;
> 261 slices retain external references, six indirect calls, four writable
> state, and four machine operations. The 12 remove 30 static donor-edge
> occurrences, including `time64_to_tm` (10), `__msecs_to_jiffies` (five),
> and `pid_task` (five). Four were also original P imports. Indirect calls
> through `fwnode` operation pointers remain unbound. No compiled
> export or native donor was bound, so these static edge counts are not runtime
> `D_L`. Raw candidate slices, statuses, and build logs:
> `results/u-imports-closed-leaves-strict-20261002/`; 37-object coverage and
> per-unit frontiers: `results/u-imports-closed-leaves-strict-37-20261002/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,044 regular files and read 379 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-imports-closed-leaves-strict-20261002/closed-leaves.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-imports-closed-leaves-strict-20261002.tar.gz.key-001.csv](u-imports-closed-leaves-strict-20261002.tar.gz.key-001.csv).
