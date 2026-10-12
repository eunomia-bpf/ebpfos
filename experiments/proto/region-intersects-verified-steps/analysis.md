# Resource intersection, descendant coverage and parent resumption, 2026-10-12

Raw: `results/proto-region-intersects-20261012-preflight/`, `-01/`, `-02/`.
Preflight performs one recursive extraction from canonical IR without a guest.
`-01` runs original Linux and compiled source in separate KVM guests. `-02`
loads the exact positive objects on the same image for complete named checks,
without executing source entries. No compiler or guest attempt fails. The
borrowed unused parser main retains its existing return-type warning; it is
not called. [attempts.csv](attempts.csv) preserves all three scopes.

The preceding prototype selected this function. Completed WK `163930Z`
reports its jump-limit rejection blocking 841 overlapping BusyBox paths.
The newer native-aware wave has joined compilation, while its own-body,
closure and updated blocker ranking remain pending. The declared-native
stage is read and respected. This selected private fixture establishes no
WK admission delta or replaced BusyBox path; no native registration or new
KOperation is needed.

The canonical body is a complete leaf with three loops and no assembly.
Its optimized physical interface takes a first child pointer and four scalar
query arguments, retaining the caller's parent-child load as a caller concern.
The actual resource layout is 64 bytes: range endpoints at 0/8, name at 16,
flags/descriptor at 24/32, parent/sibling/child at 40/48/56. The test supplies
valid ordered, contained resource trees; names are deliberately unrelated
unused data. The compiler verifies this layout before constructing fixtures.

For each overlapping top-level resource, a direct type match contributes a
matching resource and skips its descendants. An unmatched outer resource
walks descendants. Matching descendants advance the uncovered start; a gap
or exhaustion leaves an unmatched contribution, while coverage through the
outer intersection's end removes it. A matching descendant beyond the cursor
already contributes a type before the gap exits. With no type match the result
is disjoint, even if there are unmatched resources. Otherwise an unmatched
contribution yields mixed; its absence yields intersects. Undefined holes
outside defined resources do not contribute to the unmatched count.

An independent model collects matching descendant intervals from semantic
parent indices and unions them, instead of repeating Linux's pointer walk,
coverage-cursor update or early-break code. It checks the original result on
1,584 inputs. The read-observation clone agrees with the original, and both
leave the full input image untouched. Trace pointer values are normalized
between actual native addresses and the compiled private arena; scalar
endpoints, flags, descriptors and read order are compared directly. The model
uses wider interval endpoints at UINT64_MAX. Test query sizes are positive
and do not wrap; zero/wrapped requests and counter overflow remain untested.

The unchanged generic cut finds outer-resource, descendant and parent-climb
loops at depths 1/2/3. It saves predecessor and cross-block values, including
nested-header loads, before redirecting each taken backedge to a pending
return. The 432-byte record uses the existing 54 full-width cells, including
48 spills. The coverage cursor, current outer boundary and type/other counters
must survive a parent-climb resumption without re-entering either enclosing
header. Source exits and early complete-coverage branches remain intact.
The README supplies U the exact cut positions, saved values, phases and
statuses. No carried-state representation is changed.

Uncut BPF load rejects at 8,193 jumps after 91,753 processed instructions,
2,292 total and 665 peak states. The primitive/group admit at 552/615
processed instructions, 35/43 total and peak states, with the same 1,000,000
instruction and jump limits. Complete logs independently check `region_step`
and the sixteen-call group. Positive objects remain byte-identical during
named loading; translated/JIT sizes, image hashes and verifier work match
compact execution loads. Diagnostic log capacity alone changes to retain
names. The uncut entry never executes.

Both accepted forms finish 1,584 comparisons, with 600,692 ordered reads in
total and zero errors. Every pending prefix matches the native trace, preserves
input bytes and leaves the result sentinel untouched. Native link reads also
identify source edges independently of the generated phase counter: non-NULL
outer siblings, selected descendant children/siblings, and parents that are
neither NULL nor the current outer boundary. All single-step phase counts match
28,416/36,303/30,408 such edges. The extract records those per-case native
counts and compares both grouping sizes against them. It checks every read's
resource field and normalized link extent; the name field is never read.

Grouping sixteen calls reduces pending returns from 95,127 to 5,336, with a
maximum 511 versus 31 per request; it does not stop traversal early. Done and
invalid-phase checks preserve the entire record and source image. Results
comprise 1,072 disjoint, 309 intersects and 203 mixed cases. Coverage includes
empty roots, flat lists through 499 nodes, contiguous and gapped child
partitions, deep chains through 256, nested forests, descriptor wildcard/flag
subset conditions, inclusive endpoint equality and maximum-address endpoints.
The largest trace has 2,827 reads, within the retained 16,384-event allocation.
These are finite differential checks, not a proof or timing result.

The actual image is Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM 18.1.3 targets BPF v3; KVM has four CPUs and 1 GiB. The existing dirty
image differs from pristine upstream and current WK L1; verifier/JIT and
limits remain unchanged. Raw source/IR/tool snapshots, commands, static
LoopInfo, serial logs and guest output are compressed, with canonical inputs
and images read in place. Checked private reads establish neither live Linux
resource pointer authority nor reader locking, concurrent updates or runtime
entry integration. The accepted compiler shape is scoped accordingly.
Next distinct candidate is `find_uprobe_rcu`, subject to WK re-ranking and
existing measured questions.
