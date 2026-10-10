# Short-copy progress can differ from bytes already stored

Learned in PX1's [mapping-copy-short prototype](../../experiments/proto/mapping-copy-short/README.md).
The [analysis](../../experiments/proto/mapping-copy-short/analysis.md) cites
`results/px1-mapping-copy-short-20261010a/` and an adjacent 32-row,
31,574-byte CSV with complete blocked/final destination bytes. This is native
Linux behavior, not a compiler fix or BPF admission result.

In 32 KVM cases an original page-one fault pinned its file, dropped mmap's
read lock and slept. Main removed the whole source mapping, recorded the
blocked destination and installed no replacement. After the callback returned
VM_FAULT_RETRY, both copy_from_user and __copy_from_user returned short counts.
For destination offset d modulo eight and original prefix p=8 or 32, both
reported 64+d uncopied bytes and p−d bytes of progress.

All p=8 blocked buffers already held eight original bytes. copy_from_user
retained p−d and zeroed the rest, overwriting d earlier original stores in
unaligned cases. __copy_from_user left the buffer unchanged, retaining all
eight original bytes even when its reported progress was only one through
seven. Seven cases retained 28 total bytes beyond reported progress. With
p=32, the blocked buffer held 32−d original bytes; ordinary copies zeroed the
untouched remainder and underscored copies left it sentinel. All outside-
range guards stayed intact, and 32 objects, 96 pages and 32 pins were released.

The generic raw-copy header comment describes an unmodified tail after its
returned prefix. This whole-source-unmap race on the existing native image
records earlier original writes surviving in that region for underscored
copies; preserve the measured discrepancy rather than filling expected
bytes from the comment. These are bounded observations, not a universal
API guarantee or a diagnosis that every kernel needs a change.

Guest ERMS/FSRM features were absent. The native word-copy path's initial
store and destination realignment can overlap earlier stores; a later fault
can report a remaining count that includes already touched destination bytes.
Ordinary copy padding uses that count and can erase them. This explanation
is supported by source/disassembly and byte observations, not a trace of
faulting registers or a rule for other CPUs and lengths.

For component waits, restart and rollback, preserve bytes, returned progress
and zero-padding policy as separate state. Neither an EFAULT conversion nor
an assumed immutable stored prefix captures these outcomes. A fixture ioctl
returning zero only confirms collection here; every studied native copy was
short. File pins kept the entered callback available but did not preserve
its mapping. Native writers independently retained code/data; actual code
retirement and entry-level replay were not tested.
