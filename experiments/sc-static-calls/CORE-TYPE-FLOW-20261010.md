# SC: core callback source contracts

| Rule / prerequisite | Functions newly admitted | Differential test |
| --- | ---: | --- |
| Follow the actual BTF records on each pointer-merge input | 0; no product change | Four scoped C++ call queries agree; KVM not run |
| APIC updates and clock-source writes need complete source effects | Pending WK; both sets remain open | No new execution |

`fwnode_full_name_string` blocks **1,180 core / 13,680 image roots** in the
completed WK `110731` graph. Its pointer PHI joins BTF `fwnode_handle`
records **41803 / 41804** from the parameter and `fwnode_get_nth_parent`
return. Their complete storage graphs match, but nominal identities differ;
all three ops reads lose their field. Storage equality alone does not establish
a callable prototype or justify choosing one input's producers.

The fourth query, `ktime_get_with_offset`, retains `clocksource.read`.
WK `132432` preparation still records APIC's unassociated updates and unknown
memory writes; clock read has unknown memory writes. Recovering the firmware
fields would not remove these obligations, so no identity-merging rule is added.
Last completed headline: **2,866 admitted / 2,659 closure-complete**; no SC
admission losses. The next WK run is still in progress.

LLVM 18.1.3; canonical IR/BTF read in place. Only these two functions were
queried; no image discovery, batch or closure fixture. [Key data](core-type-flow-20261010.csv).
Raw: `results/sc-guarded-objects-20261010.tar.gz` (`calls-final.jsonl`,
`types.txt`, `checks.json`, `prerequisites.json`, C++ sources and commands).
