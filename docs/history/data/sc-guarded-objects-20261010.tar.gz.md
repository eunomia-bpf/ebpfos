# Guarded callback storage queries

Recorded from `results/sc-guarded-objects-20261010.tar.gz`, after the earlier [preparation directory](sc-guarded-objects-20261010.md) was archived by its owner. A saved C++ LLVM/libbpf probe queries `fwnode_full_name_string` and `ktime_get_with_offset` against canonical October 6 IR/BTF in place, using the recorded `94f3fef1` source baseline. Image discovery and KVM execution are explicitly absent; active WK output is only referenced as preparation context.

The [call extract](sc-guarded-objects-20261010.tar.gz.calls.csv) separates initial queries from final complete-storage comparisons. The fwnode pointer merge includes two BTF records with equal full storage graphs, but the query still has no recovered callback field. Storage agreement does not close the merge or authorize a direct target. The clock callback field is recovered and remains unchanged; its broader target/encoding/closure obligations remain open.

The [prerequisite extract](sc-guarded-objects-20261010.tar.gz.prerequisites.csv) preserves nullable targets, unassociated update sites and unattributed writes for clock/APIC dispatch. Equal paired query rows and field recovery are host facts, with no product change or stock admission. The [original extract](sc-guarded-objects-20261010.tar.gz.001.csv) retains compiler and source statements. Existing lessons cover [duplicate signature records](../../lessons/signature-btf-records.md) and [equal graphs versus callback closure](../../lessons/equal-storage-graphs-do-not-close-callback-merge.md).

Current assessment: a completed prerequisite query that documents unresolved pointer/storage/update obligations. No new pointer authority, generated dispatcher, Linux execution or WK gain follows from these tables.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
