# Observed byte widths remove one private normalization store

Execution raw: `results/proto-continuation-byte-observations-20261012-02/`.
Initial build raw: `results/proto-continuation-byte-observations-20261012-01/`.
Both retain frozen sources, selected source IR, generated IR/objects and
commands compressed. The first controller build rejects the new unbraced
nested test loops under `-Werror,-Wmisleading-indentation`; no KVM guest runs.
Adding braces and rebuilding a fresh snapshot produces one native and one
separate BPF KVM run, both controller status zero. The inherited constructor
unused-main warning and nonfatal libbpf BPF-token diagnostic remain in logs.
Scratch is archived and checked before removal, after publication.

This answers the question left by
[copy preferences](../continuation-copy-coalescing/README.md). Earlier READMEs
did not measure normalization removal or resumes with nonzero high bits.
Both retained/removed forms are rebuilt and run here, with no earlier oracle
or verdict reuse. Only `strpbrk` is extracted from durable
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`, read in place. The
recorded twenty-root priority list is already complete; this experiment
measures its continuation representation, not whole-kernel coverage.

The C++ pass groups constant record addresses by their physical slot after
interference-based allocation and copy preferences. Each address may be used
only by ordinary loads/stores. It examines every load's uses: a direct
truncation records its observed width; any other use conservatively requires
all 64 bits. Volatile/atomic or unexpected-width operations also prevent
narrow observations. The three pointer-containing cells 6/9/11 need 64 bits;
the three byte cells 7/8/10 need only eight. These are consumer facts, not an
assumption that incoming values are already zero-extended.

The pass recognizes `store zext(trunc(load cell))`. Removal requires identical
source/destination storage, observed width at most the truncation width,
ordinary 64-bit memory operations, one block and no intervening instruction
that may write memory. It removes the store and recursively deletes only
now-unused load/conversion instructions. It leaves every source byte read,
loop cut, phase, pointer conversion and live comparison in place. The
independent argument still describes the actual 96-byte record.

[Store decisions](normalizations.csv) distinguish two transfers: physical
8 → 8 is eligible; 7 → 10 still needs its copy despite both using bytes.
[Cell widths](cell-widths.csv) records pre-removal load/store counts, so the
rows describe the input to this analysis. The original interference graph
still has zero conflicting joined cells; all six storage cells stay in use.

The local preservation argument is conditional on compiler-private storage:
normalization changes only bits above the source's observed width. Retaining
the old word preserves its low byte; every subsequent cell load discards the
other bits. Later writes replace the same abstract byte. This does not require
a producer range bound and does not authorize removing an observable source
write. An external full-word read, an escaped address, volatile access or
source/record alias would invalidate this private-cell argument. The fixture's
step/group callers do not observe high bits as source state. The diagnostic
controller deliberately does observe them to confirm their changed retention.

[Measurements](measurements.csv) shows one-/sixteen-call BPF size falling
162/225 → 159/222 slots and JIT size 838/1,123 → 824/1,109 bytes. The step
falls 87 → 84 instructions, with 12 record loads unchanged and stores
14 → 13. Static IR load/store sites fall 16/16 → 15/15. Raw object disassembly
includes all local branch labels; every step memory operation uses its record
base. Low-byte masks still protect comparisons with arbitrary incoming words.

Processed verifier work falls 241/316 → 228/300; total/peak states fall
20/28 → 19/27, maximum states per instruction stays one. All limits remain
1,000,000. Named step/reader/applicable groups verify independently, with
`mem_or_null(sz=96)` for the step in all four objects. Step/group/entry stack
is zero and the reader uses eight bytes. The map remains 19,520 bytes. This
measures compiler output and verifier work, with no cycle or allocation claim.

All 1,961 original native results match the observation clone and source-order
model. For each allocation/quantum, both clean and high-bit modes preserve
1,361 matching pointers, 600 NULLs and 463,570 reads: 43,082 input and 420,488
accepted bytes. All 15,688 comparisons preserve exact pointers within each
run's allocation, full byte-read order and both source arrays. Pending returns
retain the sentinel; completed/invalid entries preserve state and add no reads.
Each mode needs 458,425/28,336 pending returns, identical per case. The longest
uses 261,631 pending single steps; the diagnostic timeout stays 1,000,000 entries.

The compiler emits the byte-cell mask 1408, selecting slots 7/8/10. The C++
controller inserts a deterministic nonzero 56-bit pattern, varying with input,
entry and cell, while preserving each low byte before every pending resume.
Across forms it makes 2,920,566 writes in 973,522 resumed entries. Returned
high-bit cell observations differ: retained/removed forms report
876,301/899,589 at quantum one and 50,904/51,583 at sixteen. These counts include
dead cells and repeated observations; they are not distinct source reads.
The changed private high bits coexist with identical source behavior. The
clean/high case CSVs are separated to keep each below 1 MB.

LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2, KVM/four CPUs/1 GiB. Both guests run
Linux 7.1.8 `b809cfaaf37b-dirty` #63, GCC 13.3.0, built October 3. Stock
image `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`, differs
from WK's current L1 context. Native runs in guest userspace; BPF runs through
test-run. No kernel, verifier or product source changes are made.

The finite patterns do not exhaust all high words or prove all-input kernel
equivalence. Stable strings, no source/record aliasing, typed source extent,
authority/lifetime, Linux fault behavior, CPU/context retention and compiled
re-entry remain open. The next question is storing carried bytes at their
source width to shrink the record without narrowing pointer cells.
