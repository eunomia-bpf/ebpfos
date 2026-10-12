# Copy preferences preserve behavior but save no instructions

Raw: `results/proto-continuation-copy-coalescing-20261012-01/`. Frozen C++
sources, shared cut, selected source IR, generated IR/objects, complete byte
streams, commands and guest/verifier logs remain compressed. One native and
one separate BPF KVM guest finish with controller status zero on the first
attempt. The constructor's inherited unused-main warning and libbpf's
nonfatal BPF-token diagnostic remain in the logs. Scratch is archived and
checked before removal, after this analysis and its extracts are pushed.

This answers the next question recorded in
[continuation storage sharing](../continuation-slot-sharing/README.md).
Existing READMEs did not measure copy preferences. Both layouts are rebuilt
and run here; no earlier oracle or verdict is reused. Only `strpbrk` is
extracted from durable `/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`,
read in place. This is one fixture after the twenty-root priority list,
not a new measurement of whole-kernel coverage.

The preceding pass finds eight carried cells, then colors their interference
graph with six storage cells. Analysis includes return-to-resume edges,
later uses and stores before an old value's last use. This prototype scans
stores whose values come from another cell's load through casts. It records
two full-width pointer transfers and two byte transfers that truncate to
8 bits and zero-extend to 64. A byte transfer is not a full-width identity
for arbitrary incoming storage.

The C++ pass processes full-width transfers first. It joins their groups
only when no original interference edge connects any pair of members, then
does the same for converted transfers. Greedy coloring of the contracted
graph assigns physical cells. All original interference edges are checked
against the resulting colors. Every load, store and conversion remains in
LLVM IR. The cell addresses cannot escape; record storage is separate from
source objects. These are compiler storage decisions, with no bytecode
rewriting or verifier changes.

[Transfers](transfers.csv) records four candidates per allocation:

| Logical cells | Transfer | Interferes | Greedy shares | Preferences share |
|---|---|---|---|---|
| 9 → 12 | input pointer, full width | no | yes | yes |
| 6 → 11 | accepted pointer, full width | yes | no | no |
| 8 → 13 | input byte, narrow/widen | no | no | yes |
| 7 → 10 | accepted byte, narrow/widen | yes | no | no |

The captured accepted pointer and first byte must survive later outer visits,
so their storage stays separate from the changing inner cursor/byte.
Preferences replace greedy's 8/10 sharing with 8/13 sharing; 9/12 still share.
Both layouts retain six cells plus six fixed words: 96 bytes. The independent
step's actual verifier argument reports `mem_or_null(sz=96)` in all four
loads. The graph has zero joined interfering pairs.

[Measurements](measurements.csv) shows identical work. The step's emitted
BPF contains 87 instructions, 12 full-width record load sites and 14 store
sites in both allocations. Raw `object-301.log.gz` and `object-401.log.gz`
include complete disassembly with local branch labels. All step memory
operations use the record base; the reader is a separate function. At the
outer header, the preferred layout still loads offset 64, masks to `0xff`
and stores back to offset 64. Putting the byte transfer in one cell does
not by itself remove this normalization. No byte-range assumption is added.

At one/sixteen calls per entry, each allocation has 162/225 translated BPF
slots, 838/1,123 JIT bytes and 241/316 processed instructions. Total/peak
states are 20/28, maximum states per instruction one, processed limits
1,000,000. Step, reader and applicable groups verify independently. Static
step IR load/store sites remain 16/16. Step/group/entry stack is zero; the
reader uses eight bytes. The diagnostic map stays 19,520 bytes. No cycles,
total allocation saving or minimum representation is measured.

All 1,961 original native results equal the independently observed clone
and source-order model. Each compiled form returns 1,361 matches and 600
NULLs, preserving 463,570 reads: 43,082 input and 420,488 accepted bytes.
All 7,844 comparisons match complete traces and exact pointers within each
run's source allocation, and preserve both input arrays. Pending returns
retain the sentinel; completed/invalid entries add no reads and preserve
state. Single steps/groups produce 458,425/28,336 pending returns per layout,
identical per case. The longest case takes 261,631 pending single steps;
the diagnostic controller timeout remains 1,000,000 entries.

LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2, KVM/four CPUs/1 GiB. Both guests
run Linux 7.1.8 `b809cfaaf37b-dirty` #63, GCC 13.3.0, built October 3.
The stock diagnostic image is
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
It differs from WK's current L1 context. Native runs in guest userspace;
BPF runs through test-run. No kernel or product source changes are made.

Finite cases do not prove all-input equivalence. Source strings stay stable;
source/record aliasing, typed source extent/authority, lifetime, Linux fault
behavior and compiled re-entry remain open. Arbitrary high bits on resume
were not exercised. The next question is whether source byte-width facts
can remove normalization while preserving observable behavior for such
incoming cells. Copy preferences alone have answered their question here.
