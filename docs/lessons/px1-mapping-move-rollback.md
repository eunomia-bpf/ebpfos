# Source rollback did not restore the previous fixed destination

The [native KVM prototype](../../experiments/proto/mapping-move-rollback/README.md)
returns EIO from an original driver's mremap callback after Linux has moved
page tables. All 32 cases restore the original source mapping, fields and
payload, including warm translations without additional faults. The temporary
destination VMA closes. But all 16 previously occupied fixed destinations
lose their earlier mapping and release its reader. mincore then reports
ENOMEM there. This holds for ordinary and MREMAP_DONTUNMAP moves.

The trap is treating a returned error and intact primary object as evidence
that every earlier effect was reversed. Linux restored the source but did
not restore another owner's displaced mapping. A replacement transaction
needs to account for each affected object and external registration before
claiming that a failure leaves the old version intact. Restoring one set of
page tables does not supply an inverse for previous destination removal.
This does not accuse Linux of breaking a complete-rollback guarantee;
it exposes the narrower behavior of this syscall for compiler/runtime design.

Local [`kernel/mm/mremap.c`](../../kernel/mm/mremap.c) removes the fixed
destination in `mremap_to` before `copy_vma_and_data` copies the source VMA,
moves translations and calls the driver. On callback error, translations
move back and the temporary VMA is removed. No path in that recovery
recreates the previous destination. DONTUNMAP completion applies only to
success. [`kernel/mm/vma.c`](../../kernel/mm/vma.c) opens copied original
VMA state with a file reference and closes it before file release, matching
the observed temporary source-derived owner and displaced-reader release.

The [analysis](../../experiments/proto/mapping-move-rollback/analysis.md) and
[32-row CSV](../../experiments/proto/mapping-move-rollback/measurements.csv)
cite retained compressed raw at `results/px1-mapping-move-rollback-20261010a/`.
Failed moves take 4.480–20.720 µs. All 3,072 updated source bytes match; all
64 objects and 192 pages are freed, with 80 opens/closes balanced and 32
recorded callback errors. Timings include scheduling and validation and are
not bounds. The callback performs no additional side effect beyond recording
its failure; arbitrary callback cleanup remains untested. Companion writers
and the control file independently pin native code. No eBPF replacement,
transaction implementation or frame quiescence was tested. LS owns the index.
