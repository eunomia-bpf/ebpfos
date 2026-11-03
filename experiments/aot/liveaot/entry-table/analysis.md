# One entry-reservation table for AOT images

REVIEW-045 remains applicable to the original implementation: the AOT linker
emits a second table that the compiler's existing reservation reader cannot
consume. This repair emits retained JIT sites into the existing functions,
offsets and count globals, including the shared canonical-NOP flag. There is
one published table. No instruction or reservation is inserted into a body.

The relocatable editor preserves unchanged native reservations and their
original offset flags. It retires records for every replaced physical body,
including aliases, then adds only real JIT patch instructions. Existing weak
and defined symbol identities are rebound to the combined immutable arrays.
A replacement without an actual five-byte site does not inherit a stale one.
The existing host control now checks direct-symbol and section-plus-addend
relocations and runs the production compiler reader on the linked result.

The compiler also needs canonical-NOP decoding. A preexisting shared draft
contains this together with a separate skip-mismatching-text behavior; its
owner is not established. LIVE leaves that working file untouched and
publishes only an independently written minimal HEAD patch for flag decoding,
retaining HEAD's refusal behavior. Clang's temporary file overlay qualifies
that exact candidate: all 15 existing reader controls and both linked-table
variants pass. The foreign skip behavior is excluded.

The actual full AOT5 image exposed one further reader defect: entry-points
returned 5 before considering reservations when optional ftrace boundary
symbols were absent. The existing reader now accepts an absent pair and
keeps malformed/ambiguous pairs as errors. Its exact strict candidate then
parses the complete actual AOT5 table successfully, with an empty compatible
function request so no ABI or coverage claim is manufactured.

The new AOT image is linked from the same complete retained Native2 export
through the existing Kbuild tree into a versioned output directory. Original
Native2/AOT4 inputs and the completed failed whole-input transaction remain
unchanged. Native2/AOT5 boot and all configured BusyBox/virtio outputs and
console bytes match. All 22,054 declared sites have distinct addresses and
matching original instructions in the actual final ELF. Linux's existing
__start_rodata/__end_rodata range is used, as in the production reader;
.rodata already inherits SHF_WRITE in the original Native2 image.

The existing canonical entry control also passes on the real full AOT5:
four programs load, two resident targets publish and restore, and two retired
init copies remain load-only. Its old four-body compiler intake predates
Native2; the observer and native workload oracle match Native2. This is a
cross-capture mechanism regression, not a complete-producer transaction or an
M4 count. Its owning report retains that provenance and the exact receipt.

The kernel source's duplicate scanner is removed in a separate working hunk,
with the existing core-text lifetime predicate retained at the common reader.
That source was captured in the new whole-network Native8 build. The frozen
AOT5 reader still contains the old, inactive optional arm: the writer emits
no symbols for that second table. Parent kernel pinning and a valid-site
execution of the new Core noinstr protection remain separate pending work.
The full recomposed producer, per-scope variants and definition-copy closure
must pass before any whole-image live_replaceable value is reported.
