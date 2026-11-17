# 566 of the 1,076 negative-offset rows are untrusted reads

Census 917, full-log classification. The family
`R<n> is ptr_<t> invalid negative access: off=<0` splits by the refusing
register's trust state:

| Register printed on the refusing line | Rows |
|---|---:|
| `untrusted_ptr_<t>` | **566** |
| trusted (`ptr_<t>` / `Ptr_<t>`) | 509 |
| **total** | **1,076** |

Two shapes, both from census logs:

```
; bdev.c:397
0: (bf) r7 = r1                  ; R7=untrusted_ptr_inode(id=1)
1: (79) r1 = *(u64 *)(r7 -640)
R7 is ptr_inode invalid negative access: off=-640

; bio.c:766
2: (07) r2 += -232               ; R2=untrusted_ptr_hlist_node(id=1,imm=-232)
4: (79) r2 = *(u64 *)(r3 +16)
R3 is ptr_hlist_node invalid negative access: off=-216
```

Pointee types: `list_head` 344, `inode` 291, `device` 108, `hlist_node` 53,
`work_struct` 45, `callback_head` 36.

## Why the offset is negative

It is the lowering's **base choice**, not an out-of-object read. The compiler
places the base inside the object and reaches an earlier field with a
negative displacement. `bdev_free_inode` reads `inode` at -640; the address
lies in the same allocation the native function's own load addressed.

`check_ptr_to_btf_access` refused at `off < 0` (verifier.c:9326) **before**
asking `btf_struct_walk`, which needs `off >= 0` and
`(u64)off + size <= t->size` (btf.c:7457, 7500). So the walk was never
consulted for these loads, and the offset's sign alone decided the outcome.

## Why an untrusted read is safe at any offset

`PTR_UNTRUSTED` is exactly the type whose loads the JIT converts to
`BPF_PROBE_MEM` (fixups.c:1016, with `type == BPF_READ`): a bad address
faults and yields zero. A component skips that conversion
(`!env->prog->aux->ebpfos_component` at fixups.c:1016), taking the source
invariant the native function relied on instead — the same basis fix 6's
option A uses for a positive offset outside every field view.

## Change

`kernel/kernel/bpf/verifier.c`, in `check_ptr_to_btf_access` at the
`off < 0` test. For `PTR_UNTRUSTED && BPF_READ && value_regno >= 0 &&
!type_is_alloc` it now:

1. asks `btf_struct_access(..., off, ...)` and keeps the verdict when the
   walk describes the field (a pointer field stays a `PTR_TO_BTF_ID` with
   `PTR_UNTRUSTED`, a scalar stays a scalar);
2. otherwise takes `SCALAR_VALUE`, prints
   `relies on verifier option A: probe-safe scalar read at a negative offset`,
   notes the probe-read scope, and marks the register through the same
   `mark_btf_ld_reg` + `check_btf_field_ranges` path the positive option-A
   load uses.

Writes, allocated objects, `MEM_USER`, `MEM_PERCPU` and a NULL value register
keep the old refusal verbatim. Kernel `51e0ffc78`, parent pin `8c7e073f15`,
pushed to `ebpfos/v7.1.8`.

## Status

`verifier.o` builds (19:55, 445,368 B; no new warning). **Not in census
934's image** — 934 runs the 18:07:52Z base at kernel `6f62d6e8f`. The 566
rows are measured only after the next Native rebuild.

The 509 trusted rows are a separate decision: a trusted pointer's load has
no fault-handled form (fixups.c:1016 requires `PTR_UNTRUSTED`), so accepting
a negative offset there is a claim about the base point the lowering chose,
not about fault handling. Not changed.
