# Operations-table pointer identity can identify an object type

Linux class predicates compare a file’s operations pointer with a canonical table: see `proc_ns_file` in `fs/nsfs.c` and `is_file_epoll` in `fs/eventpoll.c`. Cloning that table can change the predicate even when every method has a valid prototype. Source review exposed this limit after the RT VFS candidate passed its RNG trial; no namespace regression execution is claimed. The final [memory-device trial/CSV](../archive/experiments/rt-linking/memory-device-views-20261024/analysis.md) keeps binding in the owner’s existing dispatcher, where tables remain fixed and have no pointer-identity type protocol. Other file classes keep their canonical pointers. The withdrawn image and patch remain in raw evidence; valid function ABI and retained code references alone do not establish this object-type invariant.


The [October27 constant-record analysis and CSVs](../archive/experiments/rt-linking/table-records-20261027/analysis.md)
finds the same identity obligation behind stored table pointers. An early,
uncommitted prototype seeds reads by LLVM record name and field offset.
A cast to another record layout preserves the stored pointer's byte position
but changes that key, allowing an unknown consumer to escape the analysis.
Two synthetic tables are wrongly eligible in the host counterexample; that
prototype never executes in KVM. The implemented rule follows byte offsets
from the actual immutable local constant record, with whole-record array
strides and each call's actual constant callback arguments. Both counterexample
tables then refuse. Unknown or replaceable consumers, unresolved offsets,
partial pointer reads and record escapes stay refused. The complete configured
scan gains eight procfs tables without losses, with separate native KVM
comparisons through the existing library and command. This is scoped binding
and execution evidence, not a general object-lifetime or concurrent-switching
proof. Preserve the source record's storage identity across casts before
using its loads to close a table's address-use graph.
