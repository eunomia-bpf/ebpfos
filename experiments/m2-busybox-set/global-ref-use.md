# Native ops-table address uses behind missing BTF callbacks

The four clean-image missing-BTF symbols that are defined in the same linked
IR are callbacks inside native ops-table initializers. The selected root
functions do not directly call any of those callbacks. An LLVM IR audit of
the exact `08c459978` linked image found these uses:

| Root function | Referenced native table | Root IR use | Callback reported by libbpf |
| --- | --- | --- | --- |
| `post_init_entity_util_avg` | `fair_sched_class` | compare table address | `enqueue_task_fair` |
| `splice_folio_into_pipe` | `page_cache_pipe_buf_ops` | store table address | `page_cache_pipe_buf_confirm` |
| `memfd_check_seals_mmap` | `shmem_aops` | compare table address | `noop_dirty_folio` |
| `xattr_resolve_name` | `bad_inode_ops` | compare table address | `bad_inode_lookup` |

The generic `global_ref_audit.cpp` reads the same linked LLVM module and the
extern audit TSV. For each first missing same-IR function, it identifies the
global initializer containing that function and classifies direct uses of
the global in the root IR. It does not infer transitive use through other
functions. The result explains the failed broad-closure trial
(`extern-closure.md`): copying 11,000 callback definitions does not provide
the native table's address identity. The store case also needs the actual
native table reference in the receiving object. A future lowering needs a
typed native-global handle/reference effect that preserves those semantics;
substituting a BPF copy of the table would change them.

This is a host-side IR diagnosis of previously observed matching-image KVM
libbpf failures, not a new verifier admission or component execution. Raw
compiler log and classified rows: `results/m2-global-ref-audit-20261002/`.
The matching-image KVM evidence is in
`results/m2-busybox-clean-line-census-20261002/census/guests/0/guest.log`.
Arena compat isolation is not verification.
