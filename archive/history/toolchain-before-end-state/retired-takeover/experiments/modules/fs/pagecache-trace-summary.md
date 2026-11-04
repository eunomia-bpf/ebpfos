# Live ramfs page-cache path, 2026-10-02

An optional tracefs/kprobe mode in the mounted ramfs KVM oracle records
generic page-cache function entries during three 16 KiB checksum rounds on
one open file. The uninstrumented control and traced run both passed on clean
kernel `7.1.8-00226-gda9178954994`; the routed round made two native
file-ops entries. This is a live native-path measurement, not a component
load or takeover.

| Probe | Calls |
| --- | ---: |
| `generic_file_write_iter`, `generic_perform_write` | 3 each |
| `filemap_add_folio` | 4 |
| `copy_folio_from_iter_atomic` | 12 |
| `generic_file_read_iter`, `filemap_read` | 3 each |

The four `filemap_add_folio` calls occur during the first write of four pages;
later writes reuse those page-cache entries. This is direct evidence that the
live workload mutates shared Linux page-cache state. Moving ramfs read/write
ownership therefore needs a state boundary for folios and their mapping,
alongside terminal iterator effects. That boundary is still open; the trace
does not enumerate every inlined operation or prove a complete import set.

Raw guest logs and counts:
`results/m3-ramfs-pagecache-trace-20261002/{kvm/,native-control/,counts.tsv}`.
Incremental cost: zero effects, zero arch headers, zero route methods, zero
ramfs source edits; only the optional generic trace harness was added. No
arena or BPF provider ran in this experiment.
