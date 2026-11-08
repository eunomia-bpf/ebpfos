# Core registration source spans

| Rule / prerequisite | Functions newly admitted | Differential test |
| --- | ---: | --- |
| Tracepoint probe-array writes require the allocation/index relation and complete native storage views | 0; compiler unchanged | Not run; two scoped C++ queries retain both unregistration writes |
| APIC/clock sets require unavailable scheduler effects and unresolved key updates | 0; sets remain open | No new execution |

The query materializes only `tracepoint_probe_unregister` and
`tracepoint_add_func`, querying 30 stores/copies in each input: canonical IR
and WK `181917` prepared IR, read in place with canonical BTF. Unregistration's
24-byte copy (instruction 183) and eight-byte terminator (196) remain unscoped
in both; completed WK `162136` records those exact two unknown writes.
The copy's index increments only when a probe survives filtering; allocation
size comes from the earlier total/deleted counts. Neither `allocsize` nor a
NULL guard proves the relation between these separate loops. This diagnostic
supplies no new rule or whole-image closure proof; other callers were not
materialized and private inputs outside these two bodies are not reconstructed.

WK also retains `__schedule` → unavailable `__switch_to_asm` (625), eight
unassociated static updates and 18,994 unattributed writes. APIC has two known
targets but unknown updates/writes; clock read has five but unknown writes.
Their compiled-closure ranks are 9,146/9,142. The [saved CORE ranking](PRIORITY.md)
still puts clock first (1,491 CORE / 14,389 image roots), APIC first among static
bindings (1,485 / 14,368). Counts overlap. At this query, completed WK `162136` reported
2,910 own-body / 2,699 closure-complete, no losses; no SC gain is attributed.
These are that saved run’s results, not a later headline.

[Key CSV](core-registration-spans-20261010.csv). Raw:
`results/sc-core-registration-spans-20261010a.tar.gz` (C++ query, frozen compiler
sources, build log, selected LLVM IR, structured spans, saved WK source rows,
commands, LLVM/Clang 18.1.3 identity and assertions). No canonical input copies,
compiler transformation, stock load, KVM, new fixture or whole-image batch.
