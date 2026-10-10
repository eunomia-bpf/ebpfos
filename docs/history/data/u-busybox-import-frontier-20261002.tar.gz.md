# u-busybox-import-frontier-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-busybox-import-frontier-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 462,848 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/BUSYBOX-COMPILE-IN.md](../../../experiments/u-imports/BUSYBOX-COMPILE-IN.md):

> A follow-up import audit of the same guest run classified its ten first
> missing-BTF failures: one assembly static call, two reads of native mutable
> `jiffies`, six native ops-table address uses whose initializers name a C
> callback, and one direct callback-address store. Copying the callback bodies
> would not preserve the native addresses used by those instructions. The exact
> linked IR has eight aliases, only two of functions, and neither function alias
> is called by this image. Thus aliases hide no further direct C callee in this
> set. Row-level evidence is in
> `results/u-busybox-import-frontier-20261002/`; the guest admissions remain
> 22/1,071 because this audit made no compiler change or new guest run.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 10 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-busybox-import-frontier-20261002/aliases.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-import-frontier-20261002/alias-uses.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-busybox-import-frontier-20261002.tar.gz.key-001.csv](u-busybox-import-frontier-20261002.tar.gz.key-001.csv).
