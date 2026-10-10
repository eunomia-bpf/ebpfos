# SC: compiled callback imports

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Trace callback initializer references even when canonical IR has only a declaration | 0; diagnostic repair only | Existing C++ audit: 12 baseline rows unchanged; completes all 34 selected roots; no KVM execution |

WK `035509` ranks compiled imports `acpi_fwnode_device_is_available`,
`rcu_sr_normal_gp_cleanup_work`, `ftrace_stub` at **14 / 11 / 9** blocked
roots. None of these roots directly calls its missing symbol in WK's graph.
The root-only source audit finds initializer references in **11 / 11 / 8**
roots: ACPI ops-table address comparisons, RCU state reads/writes and ftrace
table uses. Four roots require inspection of their callees; this audit does
not explain those four. [52 source-use rows](code-address-imports-20261010.csv).

The old audit stops at `ftrace_stub`, a canonical IR declaration supplied by
assembly lifting. A source-use diagnostic needs the symbol, not its body.
Allowing that observation supplies no implementation or closed target set.
These imports need consistent compiled function-value representation and
publication with their storage owners; linking to native functions cannot
repair them. APIC/clock remain first priority and open on source effects.

Read canonical IR in place with LLVM 18.1.3; no image round or closure fixture.
Raw: `results/sc-code-address-imports-20261010/` (`imports.tsv`, paired audit
outputs/logs, compiler sources, `checks.json`, `command.json`), retained as
`results/sc-code-address-imports-20261010.tar.gz` after publication.
