# Native global references in the matching BusyBox image

The exact `08c459978` guest `vmlinux` (SHA-256
`834f6c0a7e17795686f2cc2bcb8eaebeca4f2f22e89c6ac9bca9bf064b053ff1`)
was checked against the linked-IR operand globals found by the generic extern
use audit. `native_global_btf.py` reads the image's ELF symbols and BTF VAR
records; its input is the audit's `uses.tsv`, with no driver-specific names.

| IR operand global | ELF symbol | BTF VAR |
| --- | --- | --- |
| `fair_sched_class` | local data | absent |
| `page_cache_pipe_buf_ops` | local data | absent |
| `shmem_aops` | local data | absent |
| `bad_inode_ops` | local data | absent |
| `current_task` | local data | type 31175 |
| `jiffies`, `phys_base` | global data | absent |
| `__SCT__apic_call_send_IPI` | global text | absent |

The four ops tables exist in the running image, but their addresses cannot
be imported as BTF VARs. Simply changing their copied IR definitions into
`.ksyms` declarations would therefore leave an unresolved import. The three
comparisons and one store need an L1 native-reference value supplied by the
route or by a generated registry linked into the same image. The store must
write the actual native table reference, so a copied BPF table or a numeric
token would change behavior. `current_task` demonstrates that the parser
does find a VAR when one exists; the earlier dead-data pass removes its
irrelevant copied initializer after P lowers the current-task instruction.

This is an exact-image host diagnostic. The paired real four-vCPU KVM load
failures are in `results/m2-busybox-prune-full-20261002/`; this audit makes
no new verifier-admission or execution claim. Arena compat isolation is not
verification. Raw table: `results/m2-native-global-btf-20261002/globals.tsv`.
