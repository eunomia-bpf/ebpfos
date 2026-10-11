# Ftrace lookup loop result

The reported run is `results/proto-ftrace-lookup-verified-steps-20261011-01/`.
Both separate native and stock-JIT KVM controllers return zero. Raw retains
frozen C++ sources and relative dependencies, selected source and generated
IR/objects, read observations, stack sizes, verifier logs, commands and full
guest output. LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2, KVM/four CPUs/1 GiB.
Both guests use existing diagnostic Linux 7.1.8 `b809cfaaf37b-dirty` #63,
GCC 13.3.0, built October 3. This is its stock verifier, not WK's current
L1 context. Command records include the actual image hash; canonical
IR/BTF and images are read in place. The original native function executes
in userspace inside its separate native Linux guest, not inside live ftrace.

WK `175901` ranks `ftrace_lookup_ip` fifth in the retained core loop/complexity
list, reaching 12,272 compiled callers. The parser's
[priority CSV](../integer-parser-verified-steps/priority.csv) preserves that
recorded graph count. These overlapping sets contain other blockers and
predict no isolated admission gain. Existing prototype READMEs contain no
measured ftrace lookup question. Only this root is extracted recursively
from WK `210138`'s prepared module; its small helpers are already inlined.
There are no retained source calls besides debug intrinsics, no supplied
native provider and no whole-image run.

The real function checks NULL and the hash's count/modified flag, hashes the
full-width instruction address, selects one bucket, follows each volatile
next pointer and compares that entry's address field. It returns the first
matching entry pointer, or NULL after the chain. Its count is never used as
a traversal bound. The C++ pass preserves this body, converts the diagnostic
return to a full-width address field, and uses the parser's generic LLVM
loop/backedge cut. It spills PHIs and cross-block SSA values into six slots.
Six adapter slots plus six spill slots occupy 96 bytes. The source's sole
backedge now saves phase one and returns pending; re-entry resumes that
header. Source exits save the complete address and set phase two. Phase zero
runs the prelude only once. No chain mask, finite-source rewrite or caller
extent guard is inserted. The primitive has default visibility after cloning
so that its actual record prototype receives independent verification.

| Calls per entry | Loaded slots / JIT bytes | Processed / states | Pending returns | Test-run calls | Source reads |
|---:|---:|---:|---:|---:|---:|
| 1 | 143 / 722 | 235 / 16 | 15,651 | 16,755 | 33,009 |
| 16 | 206 / 1,007 | 304 / 23 | 935 | 2,039 | 33,009 |

The unsplit load returns -EINVAL with `infinite loop detected at insn 61`,
76 processed instructions and seven states. Failed-load translated/JIT
sizes are unavailable; CSV zeros indicate missing measurements. Both accepted
loads name `lookup_step` as independently safe against nullable memory of
extent 96. The sixteen-call group also has its own success as `parser_group_16`;
the diagnostic reader verifies independently. The processed-instruction
limit remains 1,000,000. Reported proof work includes the entry and reader,
not just the loop. Step and entry/group stack sizes are zero; the reader uses
eight bytes. The void entry context retains an `UNKNOWN` size diagnostic
before normal entry checking; neither accepted load fails on it.

The fixture reserves 1,024 record bytes, but BTF describes only the used 96.
Its full 265,328-byte map also holds the private input and trace arrays.
A diagnostic setup entry exposes that map's input address to its controller;
the controller then fills actual pointer fields within that same allocation.
This avoids substituting bucket indices for the source's pointers. The root
still reads a 48-byte hash, eight-byte bucket heads and 32-byte entries with
the source layout. Entries occupy a nonconsecutive permutation of physical
slots, so returned addresses and trace offsets distinguish traversal position
from storage position. Unused buckets include a distracting entry when space
permits. This is mapped diagnostic storage, not original kernel object
construction, pointer authority or lifetime admission.

The native guest runs the uninstrumented extracted function on every case.
It also runs a clone that records all six source read sites, including each
volatile next read. That clone drops inherited function attributes because
logging has observable effects. Original and clone return the same pointer
and match the predetermined first matching entry, with unchanged input bytes.
The native oracle transfers normalized return addresses and ordered
offset/pointer-kind/value triples to the separate BPF guest. Only allocation
addresses are normalized; NULL remains zero and entry identities remain
distinct. BPF source loads call a nofault kernel reader at the original
address and width, with actual physical pointer fields. All reads succeed.
The trace capacity protects diagnostics and does not bound source work.

The 368 cases comprise:

- 336 tables across bucket-size bits 0/1/3/8, queries 0/1/UINT64_MAX/2^63,
  chain lengths 0/1/2/17/64, and miss/head/middle/tail/duplicate matches.
  The empty chains have only a miss case. Every populated selected chain
  contains colliding instruction addresses; hash arithmetic is unchanged.
- Twelve longer collision chains of 257/1,024/2,048 entries, testing miss,
  head, tail and duplicate matches. Duplicate cases must return the earlier
  matching entry rather than another entry carrying the same key.
- Sixteen shortcut/flag cases: NULL hashes; count zero with flags zero;
  count zero with the modified bit set; count zero with flags value two.
  The modified-bit cases traverse, while the other zero-count cases return
  early. Some are deliberately artificial snapshots with populated buckets
  and zero counts; no Linux producer protocol is inferred from them.
- Four diagnostic low-count cases: 17-/2,048-entry miss/tail walks with
  count one. These preserve the source's traversal despite that count and
  test the consequence of treating a summary field as an arbitrary loop cap.
  They are private input states, not measured live concurrent updates.

All 736 compiled completions preserve the exact returned entry, ordered
source reads and input bytes. Total reads are 66,018, at most 4,100 in one
case; all seven error columns are zero. Test-run totals include completion
and two completed/invalid-phase controls for each input, and exclude the
single setup entry for each accepted load. Userspace drives re-entry; no
compiled dispatcher is supplied. Its 8,192-call limit detects a failed test
rather than supplying an incomplete source answer.

There is only one attempt. Builds and guests pass, with the expected original
loop refusal retained. Host logs retain mixed x86/BPF target-layout warnings
before the pass selects the BPF layout, and the shared parser driver's
renamed unused function warning; that function is not called. The original
extracted function contains no assembly. This finite differential establishes
neither arbitrary RCU list lifetime and publication nor live updates, cycle
cost, arbitrary typed source pointers, compiled re-entry, WK admission gain
or kernel boot. Product code and verifier semantics remain unchanged.
