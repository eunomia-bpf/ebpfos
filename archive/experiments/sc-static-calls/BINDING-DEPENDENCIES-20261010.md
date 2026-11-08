# SC: binding values retain candidate dependencies

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Follow a referenced binding entry's candidate metadata through instruction constants and used initializers | Pending WK; expected immediate gain 0 | C++ dependency and existing extraction controls pass; KVM not run |

WK's retained `162136` prepared IR supplies eight selected APIC, scheduler,
allocation and clock bodies. The actual unit inventory gains **1,313 edges
in three bodies**, removing none: 13 APIC candidates in `update_static_calls`
and 650 tracepoint candidates each in `__schedule` and `ttwu_do_activate`.
The other five inventories, and all eight unresolved-call/assembly counts,
are unchanged. [Counts and named edges](binding-dependencies-20261010.csv).

The tracepoint sets remain broad and open. This retains their reported
candidate dependencies; it does not prove that every candidate can be stored.
APIC and clock retain unknown writes, and APIC retains unassociated updates.
Entries and missing bodies remain unresolved. Clock read remains the first
[CORE/image priority](PRIORITY.md). WK alone supplies the full admission delta.

Raw: `results/sc-binding-dependencies-20261010.tar.gz` (`inputs.json`, paired
selected collector/inventory outputs, `summary.json`, `analyze.py`, compiler
control logs and frozen sources). LLVM **18.1.3**; prepared IR and canonical
IR/BTF/images read in place. No image batch, new closure fixture or execution.
