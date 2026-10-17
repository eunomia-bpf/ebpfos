# Measured event lookup

Compressed raw `results/proto-event-file-20261013-01/` contains the selected
canonical source, unchanged generic split, generated native/BPF objects,
complete named verifier logs and two separate KVM commands/serial streams.
`results/proto-event-file-20261013-preflight/` retains the single recursive
source extraction. No canonical IR, BTF or image is copied. All first builds,
loads and guests complete; [attempts.csv](attempts.csv) distinguishes the
preflight from execution. LLVM 18.1.3/BPF v3 and the actual diagnostic Linux
image are identified in the README; it differs from WK's `084455Z` image.

The native guest calls the original source and an instrumented clone on each
of 159 unchanged private field images. Both match a separate fixture model.
The BPF guest runs two forms, compares every pending trace prefix and complete
trace against native, checks all input bytes, and checks the complete pointer
answer. All 318 comparisons and 405,886 reads match. Full record checks retain
the completion sentinel and refuse invalid phases without source reads.
Independent native trace counting matches all three single-step backedges;
[boundaries.csv](boundaries.csv) retains the precise source labels and counts.

The fixture reproduces configured trace-array/file/call offsets (592/96/120
bytes), with private class-system and tracepoint-name field images. It tests
all name-selector arms, including NULL tracepoints, NULL selected names,
NULL classes and both selector bits set. Matching entries can share identifiers;
first, middle, last and duplicate targets remain distinguishable by file
address. Long shared prefixes and event-only matches separately exercise both
string continuations. Empty lists and names retain source exits. Queries and
input fields are immutable during each call; live writer schedules are untested.

Primitive and group receive independent named successes at 469/532 processed
instructions, with 334/397 BPF slots and 1,823/2,108 JIT bytes. The 360-byte
record uses the existing full-width SSA transport without refinement. The
uncut observer retains the original loops and rejects after 163 processed
instructions; no compiler-work limit truncates a walk or comparison.

This answers a control-flow question. Private checked byte/field reads and
encoded fixture addresses do not establish live typed-pointer authority,
object lifetime, locking or same-context runtime re-entry. The source body
above these reads remains compiled. There is no new machine operation,
native-set entry, product rule, whole-image measurement or admission gain.
The [native-set plan](../../../../../docs/native-set.md) is unchanged.
