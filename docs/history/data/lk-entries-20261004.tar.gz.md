# lk-entries-20261004.tar.gz

Recorded 2026-10-10 from `results/lk-entries-20261004.tar.gz`. Run date 2026-10-04 (name); lane LK; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Entry/member update: STATUS.md and
> `results/lk-entries-20261004/r-composed/` record **24 active programs / 25 admitted
> source functions / 23 initially confirmed composed sources** on R's original
> route image, with zero fallback/native imports and identical BusyBox output.
> The VMA helper has no own entry: three members, two entries, two helper copies.
> Selected policy stays 1 global/4 static, duplication is 1.2. All five selected
> sources execute every epoch. Later totals 23/22/24 are incidental activity,
> not a claimed gain. Twenty cached providers remain unchanged; the loader
> excludes legacy objects by `members.tsv`, not just exported entries.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [lk-entries-20261004.tar.gz.001.csv](lk-entries-20261004.tar.gz.001.csv).
