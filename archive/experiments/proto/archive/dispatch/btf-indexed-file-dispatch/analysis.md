# Resolve immutable call metadata once

The first construction and three real KVM boots complete under
`results/proto-btf-indexed-dispatch-20261015-01/`. Native, linear and indexed
arms reuse one image, module, BPF caller and controller. Only the module's
initial `indexed` parameter differs. Both compiled arms preserve all 96
native returns/positions/cursor predicates and all 288 target refusals per
arm, zero errors. The adjacent CSVs retain every case and exact timing sample.
Both BPF verifier logs retain 86 processed instructions under 1,000,000.

Moving core-function start and FUNC_PROTO resolution to initialization changes
median dispatch times from 5.714–5.716 ms to 850–1,220 ns. Native callbacks
are 40–70 ns. These are this run's paired observations, not an isolated delta
from the preceding prototype's 4.54-ms result. Repeated symbol/BTF discovery
has moved out of the call; unchanged full prototype comparison remains in it.
Preparation constructs three 16-byte records, taking 21.974 ms in the indexed
guest. All arms build the same index to keep code and setup comparable, even
when the old path does not use it. Initialization and call timing stay separate.

Each indexed entry first passes the original callable catalog, core-text,
exact-symbol, unambiguous BTF and complete-prototype checks. Sorting and
exact-address lookup preserve refusal of NULL/interior/unregistered pointers;
the call still runs the original type-comparison function. Metadata is written
only during initialization, annotated __ro_after_init and emitted in the
corresponding module section. No code or verifier outcomes are cached. This
relies on fixed core-function and vmlinux-BTF lifetimes, not on an untested
invalidation or dynamic update protocol.

The caller and controller retain the previous source signatures, file
acquisition/release and sleepable entry contracts. SC's guard is a frozen
input from `results/proto-btf-file-dispatch-20261015-10/`. Original callback
bodies are native, and the field getter is native; full VFS callers and BPF
callee publication are not admitted by this experiment. Private file position
and cursor presence are observed; full internal dentry effects are not.

Raw includes frozen sources, module/caller objects, commands, source-site
inspection input, verifier logs, all KVM outputs and setup times, compressed.
The image remains Linux 7.1.8 #63, GCC 13.3.0/binutils 2.42, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`;
BPF is LLVM 18.1.3/v3. It differs from WK's current image. Temporary work is
removed, canonical IR/BTF/images are not copied, and no workstream build tree is
retained. A first report used an unsupported re.Match slice and raised
IndexError after all guests completed; explicit groups repair only reporting,
with no KVM retry. The retained note identifies this as an observed exception
summary rather than a captured original stderr stream.

SC can use this publication-time metadata shape while preserving the typed
entry. General catalog size, callable ABI production, type changes, module
lifetimes and concurrent publication remain open. U's earlier measured
may_goto/error handoff remains unchanged; no duplicate loop experiment ran.
