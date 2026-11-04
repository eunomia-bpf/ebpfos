# Moving the record preserves actual BPF execution

Raw: `results/proto-continuation-record-relocation-20261012-01/`. Frozen
sources, shared cut, selected IR, objects, complete byte streams, commands,
stack and guest/verifier logs remain compressed. One native and one separate
BPF KVM guest finish on the first attempt, both controllers returning zero.
The inherited constructor unused-main warning and nonfatal libbpf BPF-token
diagnostic remain in logs. Expanded compiler/guest/report scratch is archived
and checked before removal, after publication.

This answers the question left by [byte storage](../../../../../archive/experiments/proto/archive/loops/continuation-byte-storage/README.md).
Earlier timer/watermark and string-cut prototypes moved records during native
execution while separately measuring BPF admission. The
[capture lesson](../../../../../archive/lessons/checkpoint-scalar-snapshots.md) records
an earlier string test that copied through heap storage but still executed at
the old address. This experiment checks the record address in executing BPF,
not only the host copy. Both fixed/moving controls run here, with no previous
oracle/verdict reuse. Only `strpbrk` is extracted from durable
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`, read in place. No
whole-kernel coverage measurement follows.

The compiler retains the preceding packed cut: six header words, three aligned
64-bit encoded source pointers, three byte cells and five padding bytes, 80
bytes total. Step/group BTF describes that actual layout; their independent
verifier arguments report `mem_or_null(sz=80)`. All record addresses in the
step are computed from its current argument. Source reads still use the
captured source cursors and first accepted byte.

The new LLVM fixture entry chooses between two explicit map lookups, merges
their pointers, checks lookup failure, prepares source argument cells and
calls the same step/group. Each map value is bounded to 80 bytes. The entry
also writes its actual record pointer to a diagnostic word. The byte reader
uses source bases kept in the separate global-data map; moving a record does
not move either string. No bytecode patch or verifier change is made.

[Allocations](allocations.csv) records actual singleton array maps: quantum
one uses record IDs 2/3 and source ID 5; sixteen uses 6/7 and source ID 8.
Each record value is 80 bytes; source/diagnostic storage is 19,520. These are
separate maps kept alive through their cases, rather than offsets within one
record allocation. Map IDs alone are not the execution evidence: the reported
kernel record addresses are checked after every entry.

Fixed mode always uses record A. Moving mode copies all 80 bytes to the other
map after each pending return, then overwrites the old record with `0xcc`
and invalid phase 99. The next entry selects the destination. It must report
a different address; later uses of each allocation must retain its known
address. Completed/invalid diagnostic entries keep the current allocation.
The inactive value must still equal the invalidated record after every
invocation. These checks catch executing or writing the old allocation.
They are diagnostics for the observed relocation trap, not product gates.

All 486,761 pending moves change the execution address: 458,425 at quantum one
and 28,336 at sixteen. The logical copied payload is 38,940,880 bytes, without
a bandwidth claim. [Case tables](moving-cases.csv) retain first/last addresses;
last placement follows pending-count parity. Across both modes there are
989,210 address comparisons and 997,054 inactive-record checks, all passing.
No old-record access causes an invalid-phase return. Fixed/moving cases have
identical per-case results, reads, calls and pending counts.

All 1,961 original native results equal the observation clone and source-order
model. Each quantum/mode returns 1,361 matching pointers and 600 NULLs and
preserves 463,570 reads: 43,082 input and 420,488 accepted bytes. All 7,844
comparisons preserve exact pointers within each run's source allocation,
complete read order and both arrays. Pending returns retain the sentinel;
completed/invalid entries preserve both record and source/diagnostic state,
adding no reads. The longest case uses 261,631 pending single steps; the
controller's diagnostic timeout remains 1,000,000 entries.

[Measurements](measurements.csv) records 181/244 translated BPF slots,
910/1,195 JIT bytes and 256/319 processed instructions. Total/peak states are
20/28, maximum states per instruction two, processed limits 1,000,000.
Step/reader/applicable group checks are independent. The step still has 73
instructions and twelve loads/thirteen stores: eight word/four byte loads,
eight word/five byte stores. Its IR has ten word/five byte load/store sites.
Step/group stack is zero; entry and reader each use eight bytes. A C++ host
report reads the 36 actual step/group BTF field rows through libbpf's C API.

Both modes share their loaded object, so no static verifier or code-size delta
is assigned to movement. The entry's map selection, lookup and diagnostic
stores change the setup versus preceding global-data placement. The reported
19,680 bytes are the three identified map-value sizes, excluding map overhead.
No cycle, allocator-cost or general performance improvement is measured.

LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2, KVM/four CPUs/1 GiB. Both guests run
Linux 7.1.8 `b809cfaaf37b-dirty` #63, GCC 13.3.0, built October 3. Stock image
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`, differs
from WK's current L1 context. Native runs in guest userspace; BPF through
test-run. No kernel, verifier or product source changes are made.

Finite cases establish no all-input kernel proof. Strings stay stable and
allocated; source/record aliasing, real source-pointer authority/lifetime,
Linux faults and concurrency remain open. The controller copies/re-enters
natively, with no same-CPU or lock/IRQ/RCU transport claim. The next question
moves the record copy into a separately verified BPF function; full compiled
re-entry remains beyond this measurement.
