# SC: source-effect prerequisites

| Rule / prerequisite | Functions newly admitted | Differential test |
| --- | --- | --- |
| Include unavailable callee effects before closing callback fields | 0; product unchanged | Not executed |
| Check NULL producers in core tracepoint registration storage | 0; three sentinel spans remain unresolved, one data-pointer store already resolves | Scoped C++ source analysis; no KVM |
| Check repeated prototype pairs in the ranked core target sets | 0; candidate withheld, all 54 comparisons unchanged | C++ BTF check only; no KVM |

WK `035509` already lifts assembly before SC discovery. Its assembly report
still leaves `__switch_to_asm` unavailable: **unbound register 4 (RSP)**,
**8,639 closures blocked**. This is a P/U prerequisite, not an SC dispatch
failure. The source-effect pass treats a writing declaration as an unknown
writer. An earlier retained discovery explicitly records this call in
`__schedule`; dropping its effect would not establish a closed target set.

WK `035509` reports retain **8 unassociated static updates / 19,377 unassociated
writes**. APIC has two known targets; clock read has five. Both remain open.
The assembly inventory is 29 lifted / 44 unavailable / 47 aliases requiring
linking. These are overlapping prerequisites, not predicted admission gains.

Read-only inspection of existing reports and pass ordering; no new census,
image batch, fixture or KVM run. [CSV](effect-prerequisites-20261010.csv).
Raw: `results/wk-20261010T035509Z/{assembly-report,static-bindings,field-bindings}.json.gz`;
historical writer row: `results/sc-hub-binding-effects-20261009.tar.gz`
(`candidate-discovery.json`, `__schedule`, instruction 625).

The four-store check uses canonical IR instructions directly; their numbers
precede WK's preparation edits. Three sentinel addresses lack a complete
resolved callback span in the retained source views; a NULL value alone does
not supply that span. Product code and target sets remain unchanged.
[Four verdicts](tracepoint-sentinels-20261010.csv); raw
`results/sc-tracepoint-sentinels-20261010.tar.gz`
(`probe.cpp`, `build.log`, `probe.log`, `command.json`, `compiler.txt`).

The prototype check uses the saved WK `110731` preparation's ranked core
fields and their observed targets, reading canonical BTF in place. Removing
completed pairs from the comparison's recursion set changes none of 54
verdicts: **49 compatible / 5 rejected** in both versions. No product change,
IR discovery, image batch or admission gain. [Comparison CSV](core-prototype-check-20261010.csv);
raw: `results/sc-core-prototype-20261010.tar.gz` (`probe.cpp`, `selected.tsv`,
`probe.log`, `checks.json`, `build.log`, `command.json`, `compiler.txt`).
The same archive retains `csv-crlf.csv` and `csv-crlf-check.log`: default CSV
line endings failed Git's whitespace check; explicit LF preserved every parsed
record. [Existing lesson](../../archive/lessons/csv-writer-git-whitespace.md).
