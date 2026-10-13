# Filesystem lookup loop cut, 2026-10-13

Raw: `results/proto-filesystem-lookup-verified-steps-20261013-01/`.
[Measurements](measurements.csv), [selection](priority.csv),
[case comparisons](cases.csv) and [native results](native.csv) extract this
completed pair of KVM executions. The README gives compiler/image identities
and exact cut positions. No whole-image batch or product edit was made.

The retained WK per-function row says compiled and unadmitted; the same
run's BusyBox dependency table classifies `find_filesystem` as `loop_bound`
on 844 overlapping paths. The executed BusyBox trace separately records one
direct event. Previous prototype READMEs contain no measurement of this
function. Hardware and cryptographic candidates are excluded.

The uncut diagnostic rejects for an infinite loop after 239 processed
instructions. Inlining the actual `strncmp` and cutting both natural-loop
backedges admits at 304/367 instructions for one/sixteen calls per entry.
Both logs retain complete named step checks; the grouped log also checks
the group. Limits are unchanged. The 248-byte state retains all conservative
cross-block demotions; its encoding was not refined.

Separate native and JIT guests match all 838 completed comparisons. Native
executes the original extracted algorithm and an observation clone; a
separate model chooses the first matching name and its preceding link slot.
The native source global is supplied by a private list-head variable. That
variable's address is normalized to the compiled fixture's head cell; other
addresses retain their offsets within the private node/string image. The
source algorithm's global/field reads and returned slot remain unchanged.

The extractor parses every native trace, deriving 3,510 list and 20,810
string backedges independently of the compiler phase counts. It also checks
exact terminal/matching slot identities, current slot values, comparison
byte progression and the later name-length byte. Compiled C++ checks every
pending read prefix against that oracle; all 25,718 pending returns retain
the result sentinel. Complete and invalid re-entry preserve full records.
All 114,422 compiled reads and all source bytes agree; errors are zero.

Private checked reads and scalar address normalization establish only this
fixture's contract. They do not admit original typed live list accesses or
prove list-lock ownership, concurrent registration, source lifetime or
same-context compiled re-entry. Large-length controls end immediately;
they do not establish general completion for arbitrary input tuples.
