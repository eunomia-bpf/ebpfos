# Mount lookup comparison

Raw: `results/proto-mount-lookup-verified-steps-20261012-01/` and
`results/proto-mount-lookup-verified-steps-20261012-02/`. The first attempt
emits the native object and all three BPF objects, but controller compilation
returns 1: its frozen sources omit `cases.h`. No guest runs. The second attempt
freezes the complete local include graph and both separate KVM controllers
return zero. Sources, the reused C++ cut, selected IR, objects, commands,
disassembly, stack sizes, complete read streams, verifier logs and serial
output remain compressed. The recurrence updates the existing
[header lesson](../../../../../../docs/dev/lessons/frozen-compiler-header-layout.md).

The [fixed priority list](../integer-parser-verified-steps/priority.csv) ranks
`__lookup_mnt` sixteenth: WK `20261011T175901Z`, load ID 13621, loop-bound
rejection, 12,263 overlapping compiled callers. Other blockers remain, so
this establishes no isolated admission gain. Existing prototype READMEs did
not measure this root. Its unmeasured detail is a two-key short-circuit walk
whose bucket depends on actual pointer addresses. The executed input is one
leaf selected from `/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc` in
place. WK's later prepared module was already pruned; this is a selected
canonical-original comparison, not a delta against that prepared pipeline.

The source computes `sum = (mnt >> 6) + (dentry >> 6)` and selects
`(sum + (sum >> m_hash_shift)) & m_hash_mask`. It reads the bucket head,
then each candidate's parent. Only a matching embedded `vfsmount` address
permits the mountpoint read. Both identities must match; otherwise it reads
the next link and repeats. There are no real callees or assembly to lower.
LLVM's source layout gives a 312-byte mount, next link at 0, parent at 16,
mountpoint at 24 and embedded `vfsmount` at 32; [layout.csv](layout.csv)
records these selected-input facts.

Native retains the original arithmetic, loads, branches and return, including
volatile link loads. Its three boot globals are rebased into the fixture and
its profiling entry attribute is removed. A second clone observes each source
load after clearing inherited effect attributes. The BPF clone routes source
loads through the stock diagnostic nofault helper, recording load width,
pointer value, relative address and original volatility. This observation
does not establish Linux's concurrent-access or RCU ordering semantics.

The generic C++ cut redirects the actual backedge to pending and resumes at
the same header. Seven conservative spills plus six adapter slots make a
104-byte record. The step contains no loop. The group makes at most sixteen
finite calls, stopping on completion. No source chain cap or verifier budget
changes. Step and reader use eight stack bytes each; entry and group use zero.

| Calls per entry | BPF slots / JIT bytes | Processed / total states | Reads | Pending | Test-run calls |
|---:|---:|---:|---:|---:|---:|
| 1 | 186 / 910 | 268 / 18 | 53,144 | 21,802 | 22,942 |
| 16 | 249 / 1,195 | 400 / 31 | 53,144 | 1,296 | 2,436 |

Unsplit rejects with `-22`, `infinite loop detected at insn 83`, after 109
processed instructions and ten states. Its failed-load code sizes are
unavailable and recorded as zero; construction uses 48 record bytes.
Accepted logs independently verify `mount_step`; the group log also verifies
`parser_group_16`. All processed-instruction limits are 1,000,000. Work and
code include observation. The private map occupies 1,119,296 bytes, including
the 856,064-byte input area and read-event buffer. Call totals include each
case's completed/invalid phase checks; two additional setup calls expose the
two actual BPF allocation bases.

All 380 native original results equal the observed clone and fixture's
expected first matching node. Both accepted forms complete all 380 cases,
preserving that node identity or NULL, every input byte and ordered reads:
22,166 parent, 7,578 mountpoint, 21,880 next-link, 380 bucket-head and 1,140
boot-global reads per form. The 22,260 volatile-tagged reads include bucket
heads and next links. Every error column is zero; all 23,098 pending returns
retain the result sentinel. Completed and invalid phases preserve the record
and fixture as expected.

The complete binary streams agree on node offsets, flags and values. Bucket
head offsets differ in 280 cases per form because allocations have different
addresses. Both controllers and the extractor check each head against its
own actual hash selection before comparing its value and remaining reads;
raw streams and case CSVs retain both bucket numbers. This is not a claim
that raw pointer addresses or the full streams are byte-identical.

Chains cover 1, 2, 8 and 32 buckets, four low-address offsets, permuted node
placements, duplicate matches and individual mismatch classes. Each fixture
node's two identities really hash to the chosen bucket. A 1,024-node miss
with all parents wrong makes 2,052 reads and no mountpoint reads; correct
parents with wrong mountpoints make 3,076 reads, including 1,024 mountpoints.
The source has no added bound: the 8,192-event diagnostic capacity and driver
timeout only bound these finite tests. No read fault or overflow occurs.

LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2, KVM/four CPUs/1 GiB. Both guests
run Linux 7.1.8 `b809cfaaf37b-dirty` #63, GCC 13.3.0, built October 3.
The recorded diagnostic stock-verifier image is
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
It differs from WK's current L1 context. Native executes the extracted leaf
in its separate guest's userspace, not live kernel mount callers.

These finite comparisons are not an all-input proof. Fixtures populate only
the fields read by this leaf; they do not construct Linux mount lifetimes,
registration, reference counts or locks. Encoded pointers and nofault reads
leave typed object authority, original fault behavior and concurrent mutation
open. Userspace test-run resumes the record; compiled same-CPU re-entry
remains open. There is no timing or product change. Expanded work is removed
only after this analysis and extracts are pushed and archives checked. Next
unmeasured ranked root: `acpi_pm_read_verified` (12,263 overlapping callers).
