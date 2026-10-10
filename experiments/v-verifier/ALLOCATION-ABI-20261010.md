# Allocator and scalarized-record argument ABI

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Pack allocator arguments; remap `alloc_size` factors or remove the hint when a factor moves into storage. Carry exact scalarized integer struct/union/bitfield values and preserve their logical types through extraction. | **No new Linux admission claimed.** Five WK caller candidates contain the blocked vmalloc call. Two touched callers now lower its nine arguments to five, but both still fail the required x86 assembly check; one backend diagnostic also reports opcode 22. Next WK full-run delta pending. | 4,096 paired native/eBPF KVM cases; zero differences across six output words, 810 distinct returns. Three named control bodies independently verified, 227 instructions processed. Exports build inputs and observe record bits, argument effects and return nullness; heap behavior and pointer reads are unproved. |

[CSV extract](ALLOCATION-ABI-20261010.csv). Raw:
`results/v-allocation-abi-20261010/`, compressed to
`results/v-allocation-abi-20261010.tar.gz`. `linux-commands.json` records only
`__vmalloc_node_noprof` and `vmalloc_user_noprof`, extracted from WK's prepared
IR in place. Whole-image verification remains exclusively WK's batch.

Host diagnostics: 1,105 record/value/effect comparisons; allocator factors
remapped/removed on definitions and calls; pointer/float/multiword records
excluded; extracted logical types retained; incompatible bitfields rejected;
native no-op and repeat lowering checked. Existing scalar-buffer, narrow-index
and address-argument tests pass. These are host checks, not guest execution.

The first private-allocator dereference control failed before any eBPF case:
the verifier followed its generated null-buffer exit. Its native cases and
stock failure remain in `generic/`; the revised result is `generic-published/`.
LLVM 18.1.3/BPF v3. Native canonical Linux and the existing test-run-enabled
Linux 7.1.8 image (#108) boot separately; exact identities are in the CSV.
No verifier, pointer-provenance, write or per-CPU rule changed. Pointer work
awaits U's decisive typed-pointer control.
