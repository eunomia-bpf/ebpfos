# An empty BPF info query still carried a pointer

The [RT component-table diagnostic and CSVs](../../experiments/rt-linking/component-tables-20261027/analysis.md)
fail both existing-image KVM regressions in link inspection with E2BIG. The
new client queried an appended operations-ID array using a zero element count.
A ctypes array of length zero still had a nonzero address, which the C helper
copied into the appended info field.

The older kernel did not implement that field. BPF info compatibility requires
unknown trailing input bytes to be zero; the count alone did not make the
pointer bytes zero. The initial count query passed, while the second empty
array query failed. Link creation had succeeded, so this was an inspection
failure rather than a verifier, ABI or execution refusal.

The prepared helper now supplies a null array pointer when the count is zero.
The corrected global and cgroup KVM replays pass 93 and 55 checks, respectively,
with 70 and 30 observed JIT calls. Their first failures and the pre-fix library
remain under `results/rt-component-tables-20261027-01/`. The [published continuation and CSVs](../../experiments/rt-linking/component-tables-execution-20261028/analysis.md) also catches the inverse case: a table-only link has zero function entries, so its target/program arrays must be null too. The corrected object path passes 53 checks and 40 observed JIT calls.

When extending an existing BPF info structure, preserve the kernel's zero-tail
contract for empty optional output arrays. A language-level empty array does
not necessarily provide a null pointer. This belongs in the cold query
adapter and adds no check to a replacement function's call path.

The compatibility trade-off is to use the kernel's ordinary structure-size
protocol instead of a version or identity check. The final existing-image
replays exercise both old and new cgroup-info layouts; they do not establish
operations-map execution on the blocked new image. Repository execution
requirements remain in [AGENTS.md](../../AGENTS.md).
