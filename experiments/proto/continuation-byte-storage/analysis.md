# Byte storage shrinks the independently checked record

Raw: `results/proto-continuation-byte-storage-20261012-01/`. Frozen sources,
shared cut, selected source IR, objects, complete byte streams, commands,
stack and guest/verifier logs remain compressed. One native and one separate
BPF KVM guest complete on the first attempt, both controllers returning zero.
The inherited constructor unused-main warning and nonfatal libbpf BPF-token
diagnostic remain in logs. Expanded compiler/guest/report scratch is archived
and checked before removal, after publication.

This answers the question left by
[observed byte widths](../continuation-byte-observations/README.md). Earlier
[byte progress](../bpf-private-continuation-byte-progress/README.md) and
[packed progress](../bpf-private-continuation-packed-progress/README.md)
changed returned scalars while retaining their private record sizes; they did
not measure this stored layout. Both word/byte forms are rebuilt and run here,
without prior oracle/verdict reuse. Only `strpbrk` is extracted from durable
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`, read in place. This is a
representation follow-up to the completed twenty-root list, not a whole-kernel
coverage measurement.

The preceding pass finds all bits observed by each physical carried cell,
then removes one redundant normalization store. Both controls use that result.
Packing groups duplicate constant addresses for each physical cell. Every
address must serve only ordinary word loads/stores; an observed width of eight
permits byte storage. Cells with any full-word consumer remain 64 bits. No
function-specific compiler case is added.

Six header words remain at offsets 0–40. The C++ allocator places wide cells
first, aligning each to eight bytes, then byte cells:

| Old cell | Source value | New offset | Access width |
|---|---|---:|---:|
| 6 | captured accepted pointer | 48 | 64 bits |
| 9 | current input pointer | 56 | 64 bits |
| 11 | current accepted pointer | 64 | 64 bits |
| 7 | captured first accepted byte | 72 | 8 bits |
| 8 | current input byte | 73 | 8 bits |
| 10 | current accepted byte | 74 | 8 bits |

[Layout](packing.csv) records both allocations. Field storage occupies 75
bytes; eight-byte struct alignment rounds this to 80, versus 96. Pointer
values remain encoded in full-width integer cells, as in the baseline; this
is not a typed Linux pointer-storage proof. Byte loads zero-extend to the
original 64-bit representation before its unchanged source consumers. Stores
truncate to eight bits. Pointer loads/stores retain their original width and
alignment. Only private cells move; source objects and reads do not.

The pass describes these offsets and field widths in LLVM debug types for
both step and group. A C++ host report reads emitted ELF BTF through libbpf's
C API: [72 field rows](btf-fields.csv) agree with the layout, including all
six header words. Actual independent argument bounds in verifier logs are
`mem_or_null(sz=96)` and `mem_or_null(sz=80)`. Step, reader and applicable
groups verify independently. The argument size is therefore not merely a
compiler-side estimate.

[Measurements](measurements.csv) shows one-/sixteen-call BPF size falling
159/222 → 148/211 slots and JIT size 824/1,109 → 761/1,046 bytes. The step
falls 84 → 73 instructions. Its twelve loads become eight word/four byte
loads; thirteen stores become eight word/five byte stores. Static IR retains
fifteen load/store sites each, now ten word/five byte. All step memory
operations use the record base in complete raw object disassembly. Packing
changes offsets, access widths and metadata together; these counts do not
isolate one verifier pruning mechanism.

Processed work falls 228/300 → 207/290; total/peak states fall 19/27 → 16/26.
Maximum states per instruction is 1/1 for words and 0/1 for bytes, as logged.
Limits remain 1,000,000. Step/group/entry stack stays zero; the reader uses
eight bytes. The 19,520-byte diagnostic map retains its 1,024-byte frame
capacity. No total allocation or cycle saving is measured.

All 1,961 original native results equal the observation clone and source-order
model. Each layout/quantum/scratch mode returns 1,361 matching pointers and
600 NULLs, preserving 463,570 reads: 43,082 input and 420,488 accepted bytes.
All 15,688 comparisons preserve exact pointers within each run's allocation,
full read order and both arrays. Single steps/groups require 458,425/28,336
pending returns per mode, identical per case. Pending retains the sentinel;
completed/invalid entries preserve state and add no reads. The longest case
uses 261,631 pending single steps; the diagnostic timeout stays 1,000,000 entries.

Scratch modes leave the six headers initialized identically, with other frame
bytes initially zero or `0xa5`. After every invocation, including completed
and invalid checks, the controller compares bytes beyond occupied storage
with their initial guard values: offset 96 onward for words, 75 onward for
bytes. All 1,994,108 checks pass, including the packed layout's five padding
bytes and unused fixture capacity. This catches a wide store crossing packed
neighbors or an incorrect offset; it is a diagnostic, not a runtime admission
check. Adjacent live byte values are checked through source results/traces.

LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2, KVM/four CPUs/1 GiB. Both guests run
Linux 7.1.8 `b809cfaaf37b-dirty` #63, GCC 13.3.0, built October 3. Stock image
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`, differs
from WK's current L1 context. Native runs in guest userspace; BPF through
test-run. No kernel, verifier or product code changes are made.

Finite cases do not prove all-input kernel equivalence. Stable strings,
private cells with no source alias or external full-word observer, source
pointer authority/lifetime, Linux fault behavior, CPU/context retention and
compiled re-entry remain open. Record allocation stays fixed during a call.
The next question is resuming the packed record from another allocation in
actual BPF execution while retaining the same captured source objects.
