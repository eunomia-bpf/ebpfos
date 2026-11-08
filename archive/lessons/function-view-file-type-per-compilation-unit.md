# A header created several anonymous-file types

The initial process-view header defined a static `file_operations` instance
and inline creation/lookup functions. All tests compiled producer and consumer
in the same C file. When a separate consumer module used that header, its
lookup compared a valid producer file with a different static instance and
refused it. Identical C definitions are distinct objects across compilation
units. Removing the file-type comparison would let unrelated files be read as
function tables and would break memory safety.

The [common-owner run](../archive/experiments/pp-process-versions/common-analysis.md)
retains the original compiled KVM failure: preparation succeeds, but the first
callback measurement stops with controller status16. A three-module rerun
passes when file creation, type recognition and release live in one kernel
implementation. Producer and consumer modules can then unload and reload
while an old table pins its independent verified program graph; the new
consumer recognizes and executes the original table. Its owner module cannot
unload while that table remains live. Both policy versions pass.

`kernel/kernel/ebpfos/views.c` now owns the single file type and exports the cold APIs.
The header exposes declarations and data layouts. Function contract checking
is unchanged. Native diagnostic oracle callbacks live with the common owner,
because table files can now outlive the diagnostic producer module. The
product implementation still leases independently verified BPF graphs.

The tradeoff is an out-of-line call during creation and lookup. Object policy
calls retain the existing bound operations slot; this introduces no lookup or
reference operation on their hot path. Same-file tests are insufficient for
an interface intended to connect independently compiled runtime components.

The STORAGE [original-symbol PoC](../../experiments/p-compiler/storage-symbols/analysis.md)
repeated this identity error in debug matching: header statics with different
native allocations shared one declaration key. Native locations are now kept
per original C file. The matching file selects its allocation, and a missing
or optimized-out instance retains its own unresolved evidence. A full-LTO host
control compares each file's native and BPF symbol operands; the existing
storage fixture also compiles its same primary C source in both frontends and
passes real runtime/AOT KVM comparisons. Raw failed and corrected controls:
`results/storage-symbols/header-unit-{before,after}.log`,
`header-storage-lit.log` and `kvm-header-units/`.
