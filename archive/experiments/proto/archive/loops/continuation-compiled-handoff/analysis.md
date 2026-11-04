# A pending step and handoff fit in one verified entry

Raw: `results/proto-continuation-compiled-handoff-20261012-01/`. Frozen sources,
shared cut, selected IR, objects, full read streams, commands, stack reports
and guest/verifier logs remain compressed. Builds, both KVM guests and extraction
pass on the first attempt. The inherited unused-main warning and nonfatal
libbpf token diagnostic remain raw. Private scratch is archived and checked
before removal, after publication.

This answers the [compiled copy](../continuation-compiled-copy/README.md)'s
next question. Earlier authored command/record loops did not hand off this cut
Linux leaf between maps. Only `strpbrk` is extracted from canonical `linked-ir.bc`,
read in place; no whole-image batch. Its historical selection was WK rank 20,
12,263 recorded compiled callers in `wk-20261011T175901Z`, not new coverage.

Actual identities: Clang/LLVM 18.1.3, BPF v3, native x86-64, C++ libbpf C API
with canonical `libbpf-current-cc0b.a`. QEMU 8.2.2 uses KVM, four CPUs and 1 GiB.
Both fresh guests report Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63, GCC 13.3.0,
October 3. Image SHA-256:
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This retained stock-verifier diagnostic image predates the newer typed-store/
global-argument extension image. No verifier semantics, budget or kernel change.

Two singleton array maps hold 80-byte records: six header words, three encoded
pointer words, three bytes and five padding bytes. Source arrays remain in a
19,520-byte map. Actual ELF BTF supplies 84 field rows; global step/copy arguments
verify as nullable memory bounded to 80 bytes. Guards precede accesses. Copy uses
the private record's genuine eight-byte alignment: ten word loads/stores and
26 emitted instructions, including the final bytes/padding. These are private
continuation accesses, not wider typed source-field accesses or typed authority
for the encoded source pointers.

C++ LLVM clones the step entry and branches on pending. It looks up/checks the
other record, calls the independently verified copy, requires success, marks
the old phase 99 and then selects the destination before returning. Completed/
invalid returns bypass handoff. Both controls invalidate only the phase, leaving
old payload for comparison. Combined comparisons restore the reported pending
phase before comparing all 80 bytes with the destination; the separate control
compares the untouched source and destination before controller invalidation.
The reported phase must be 1/2 and match the destination; the old phase must be
99. Padding starts at `0x5a`, unused destination at `0xcc`.

| Program | Steps per entry | Loaded BPF slots | JIT bytes | Processed instructions | Total/peak states |
|---|---:|---:|---:|---:|---:|
| Separate step | 1 | 181 | 910 | 256 | 20/20 |
| Separate copy | 1 | 93 | 444 | 82 | 6/6 |
| Combined | 1 | 260 | 1,296 | 403 | 31/31 |
| Separate step | 16 | 244 | 1,195 | 319 | 28/28 |
| Separate copy | 16 | 93 | 444 | 82 | 6/6 |
| Combined | 16 | 323 | 1,581 | 466 | 39/39 |

The combined image saves 14 slots/58 JIT bytes versus the two separate programs,
but processes 65 more instructions than their summed checks. All logs retain
the one-million limit. Step/reader/copy/group verify independently where present.
Step/group/copy have zero local stack, reader/entries eight bytes. Sizes come from
`bpf_prog_info`, stack from compiler sections, work from separate verifier logs.
All three diagnostic entries are loaded together; no total resident-code saving
is measured. Phase reporting raises the current separate copy's work from the
predecessor's 78 to 82.

Fresh native original/observed source execution covers 1,961 inputs. Both BPF
forms at both quanta match 7,844 pointer results and every event in 1,854,280
ordered reads; both arrays remain unchanged. Pending sentinels and completed/
invalid re-entry controls pass. NULL accept is tested only for the two empty
inputs that the source handles without dereferencing it.

Each form makes 486,761 handoffs: 458,425 at quantum one, 28,336 at sixteen,
38,940,880 logical copied bytes. All 973,522 copy comparisons, 989,210 actual
address-change/stability checks and 997,054 inactive-record checks pass. BPF's
source/destination addresses are distinct and match subsequent step addresses.
The combined controller checks BPF's next selector and leaves both record maps
untouched between resumes; only initialization and the deliberate invalid-phase
test write them.

| Form | Quantum one entries | Quantum sixteen entries | Total | Extra copy entries | Controller handoff invalidations |
|---|---:|---:|---:|---:|---:|
| Separate | 922,733 | 62,555 | 985,288 | 486,761 | 486,761 |
| Combined | 464,308 | 34,219 | 498,527 | 0 | 0 |

Counts include completed/invalid diagnostic entries. Removing 486,761 entries
and invalidation writes is a measured count, not latency or bandwidth. Native
code still initializes records, resets trace storage and invokes the next entry.
This establishes no compiled re-entry, CPU/context retention across entries,
source lifetime, faults, SMP publication or complete runtime. Next: repeat a few
handoffs in a bounded compiled outer loop before yielding, preserving remaining
Linux progress rather than capping completion.
