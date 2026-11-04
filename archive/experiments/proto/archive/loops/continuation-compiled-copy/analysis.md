# The private record copy admits and preserves the running cut

Raw evidence: `results/proto-continuation-compiled-copy-20261012-01/` and
`results/proto-continuation-compiled-copy-20261012-02/`. Frozen compiler sources,
the shared cut, named source IR, objects, full read streams, build commands,
stack reports and guest/verifier output stay compressed. Expanded private
work is archived and checked before removal, after publication.

This answers the explicit next question in
[record relocation](../../../../../../experiments/proto/archive/loops/continuation-record-relocation/README.md). Earlier
[layout migration](../../native-abi/btf-layout-migration/README.md) ran a native migration
planner; [copy preferences](../continuation-copy-coalescing/README.md) assigned
shared spill storage. Neither measured this independently verified copy of
an executing packed continuation. The original WK selection was `strpbrk`,
rank 20 with 12,263 recorded compiled callers in `wk-20261011T175901Z`.
Those are historical selection facts, not new whole-kernel coverage. The
canonical `linked-ir.bc` is read in place and only that named leaf is extracted.

Clang/LLVM 18.1.3 emits BPF v3 and native x86-64 code. The C++ controller uses
libbpf's C API and the canonical `libbpf-current-cc0b.a`. Both fresh guests use
KVM, four CPUs, 1 GiB, QEMU 8.2.2 and the existing diagnostic image, read in
place: SHA-256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
The actual guest identifies Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63,
GCC 13.3.0, October 3. This is the retained diagnostic stock-verifier image,
not the newer typed-pointer-store/global-argument extension image. No verifier
analysis, budget or kernel implementation changes are made by this experiment.

The packed record stays 80 bytes: six header words, three encoded pointer
words, three bytes and five padding bytes. Source arrays remain in the separate
19,520-byte diagnostic map; two separately allocated array-map values hold
the records. BTF is read from the actual objects using the small C++ reporter:
84 field rows cover step/group and both copy arguments. Both copy arguments
verify as nullable memory bounded to 80 bytes; guards precede accesses.
The LLVM fixed-size memcpy uses the array-record's actual eight-byte alignment.
LLVM emits ten word loads and ten word stores, including the final three bytes
and padding. The mixed record's byte fields are not widened source accesses:
these are ordinary accesses to a private continuation, not accesses through the
project's typed source-field model. The copy function is global and non-inlined,
with no loop or stack use. No native memcpy helper implements the BPF copy.

| Program | Calls per step entry | Loaded BPF slots | JIT bytes | Processed instructions | States |
|---|---:|---:|---:|---:|---:|
| Loop step entry | 1 | 181 | 910 | 256 | 20 |
| Loop step entry | 16 | 244 | 1,195 | 319 | 28 |
| Copy entry and function | 1 | 91 | 432 | 78 | 6 |
| Copy entry and function | 16 | 91 | 432 | 78 | 6 |

Loaded sizes come from `bpf_prog_info`, and work/states from each program's
separate verifier log. The copy body alone has 26 emitted instructions;
whole-entry loaded sizes include map lookups, diagnostics, the function and
kernel preparation. The step, reader, group and copy have independent global
checks where applicable. Every log retains the one-million processed-instruction
limit. The step/group/copy have zero stack use, while reader and entries use
eight bytes. Map values total 19,680 bytes per object, excluding map overhead.

Fresh separate Linux execution checks the actual unmodified `strpbrk` leaf and
its observed clone on 1,961 inputs. Native and BPF copy controls each resume the
same loaded loop object for those inputs at both quanta. Each mechanism matches
3,922 results and 927,140 ordered byte reads; together 7,844 comparisons and
1,854,280 reads. Full read streams match the source's cached-byte ordering,
including pointer identity relative to the retained input object. Both arrays
remain unchanged; pending result sentinels and completed/invalid re-entry
controls pass. Null accept is tested only with the two empty-input cases that
the original source handles without dereferencing it.

There are 486,761 pending handoffs per copy mechanism: 458,425 at quantum one
and 28,336 at sixteen, 38,940,880 logical payload bytes each. BPF copy calls
replace all native destination-record writes in the BPF-copy control. All
973,522 destination/source comparisons across both mechanisms pass before any
controller record write could mask a faulty copy. Padding starts at `0x5a`
and the unused destination starts at `0xcc`, so an omitted padding copy would
fail these byte comparisons. No controller update restores the active record
between resumes. BPF reports its source/destination addresses, checked against
the step's actual argument addresses; both records remain allocated throughout.
All 989,210 expected address changes/stabilities and 997,054 inactive-record
checks pass after old-record invalidation. Step entries total 997,054; another
486,761 test-run invocations execute the BPF copy. No latency/cycle measurement
or copy bandwidth follows from these logical byte counts.

Attempt 01 rebuilt and ran the native oracle, then libbpf refused `tc/copy`
with -EINVAL: the copy lacked a recognized program type. The loop entry had
already admitted at 256 processed instructions, but the copy's verifier log is
empty and no paired comparisons ran. Changing the copy entry's section to the
standard `tc` produced attempt 02, with both guest controllers returning zero
and 7,844 comparisons reporting zero errors. Nonfatal token diagnostics and
the inherited compiler warning remain raw. The first report incorrectly stopped
its signature scan before the numbered argument-state line and asserted;
the corrected scan reads that actual line. Guest execution was already complete
and successful, so this reporting repair required no additional guest run.

A compiled constant-size copy therefore suffices for this private record.
Encoded source addresses retain their bits, but that is not typed pointer
authority or a source lifetime proof. Native code still chooses the next
allocation, invokes the copy entry, poisons the old record and re-enters the
step. CPU/context retention, asynchronous observers, rollback and a compiled
continuation runtime are not established. The next small compiler question is
combining pending-step, copy and invalidation in one compiled entry before it
yields, keeping the same finite source comparisons.
