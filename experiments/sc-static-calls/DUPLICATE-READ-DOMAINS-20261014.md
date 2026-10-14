# Duplicate source record read domains

| Rule / group | Size | Functions newly admitted | Differential test |
|---|---:|---:|---|
| Retain every exact BTF record alternative on callback reads | 11 BusyBox functions; seven reads recover fields/prototypes in six | 0; WK pending | Not run; existing object-type suite and 11 new controls pass |

The complete paired group uses WK `181433Z` native IR and canonical source
BTF in place, with frozen compiler `06e81a8ea`. Duplicate `file`, `inode`
and `task_struct` graphs supplied only memory effects; callback reads now
retain all matching producer domains. Nominal object types, write authority,
source call prototypes and unknown writers stay unchanged. Remaining bodies
are lazy, so this check establishes no closed target set or compilation gain.

M2's existing reachability tool gives overlapping source reach of
**1,577 CORE / 14,853 image / 841 BusyBox** for the group; the six recovered
functions reach **1,577 / 14,852 / 840**. These are priorities, not admission
predictions. The leading 75-root unknown-writer group stays open; complete
scalar-effect screens found no applicable new providers. The native wrappers
also retain tracepoint/frame effects, so their proposed refinement was withheld.
[Key counts and every scoped call](DUPLICATE-READ-DOMAINS-20261014.csv).
Compressed queries, frozen tools, control results and setup failures:
`results/sc-duplicate-field-reads-20261014/evidence.tar.gz`. No new KVM run,
image copy or whole-image compiler batch.
