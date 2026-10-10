# SC: code references in source data

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Include function values from used initializers and instruction operands in the compiled dependency graph | Pending WK; 31/34 selected roots recover their reported import; 222 edges added, none removed | C++ graph controls and existing extractor controls pass; KVM not run |
| Rank completed WK `132432` with M2's SCC tool | No per-rule credit; 2,904 own-body / 2,696 closure-complete, no admission losses | 2,051 core rows and four independent traversals agree |

The shared C++ collector supplies both the batch inventory and source splitter.
It follows aggregate constants, aliases and cyclic data initializers, caching
only completed walks. Module retention lists and debug metadata do not introduce
dependencies. A mutable callback's unresolved target set stays unresolved.

The canonical query covers only the 34 previously reported import roots, with
IR read in place. The product inventory recovers `rcu_sr_normal_gp_cleanup_work`
in 11 roots, `ftrace_stub` in nine, and `acpi_fwnode_device_is_available` in 11.
Three further firmware roots reach the import through callees. Those callees'
inventories supply the transitive edges in WK's next normal run. There are 24
distinct additional functions; supplying a symbol still requires its complete
compiled/admitted dependencies. Neither RCU nor the ACPI provider has a checked
own-body verdict in the saved run, so no admission gain is predicted from the
symbol repair alone.

Current first priority: `clocksource.read` (**1,491 core / 14,389 image roots**).
APIC read is **1,485 / 14,368**; both remain open on source effects.
[Full ranking](priority-132432.csv); [scoped key data](code-dependencies-20261010.csv).
Raw: `results/sc-code-dependencies-20261010.tar.gz` (paired inventories,
canonical query, controls, builds including failed include-path invocations,
frozen sources, `checks.json`, `priority.json`, and M2 ranking script).
No image compilation round, trampoline compilation or entry execution was run.
