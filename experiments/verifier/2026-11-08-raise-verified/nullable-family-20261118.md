# The `_or_null_` family: 1,116 rows, and only 162 of them are source-tested

Census 950's `_or_null_` refusals are the second-largest remaining group by
count. Every one of them is `invalid mem access '<type>_or_null_'`, i.e. the
verifier reached a dereference of a pointer it models as possibly NULL without
a NULL check. This record splits them by what the source actually says.

## Measured

All rows from full diagnostics (`diagnostic`, not `first_diagnostic`), 950:

| type in the diagnostic | rows | rows where the register is compared with a value |
|---|---:|---:|
| `untrusted_ptr_or_null_` | 608 | 122 |
| `ptr_or_null_` | 185 | 23 |
| `mem_or_null` | 161 | 5 |
| `trusted_ptr_or_null_` | 131 | 6 |
| `untrusted_btf_func_or_null` | 23 | 6 |
| `rdonly_mem_or_null` | 3 | 0 |
| `rdonly_untrusted_mem_or_null` | 3 | 0 |
| `btf_func_or_null` | 1 | 0 |
| `percpu_untrusted_ptr_or_null_` | 1 | 0 |
| **total** | **1,116** | **162** |

The 954 untested rows split the same way: 486
`untrusted_ptr_or_null_`, 162 `ptr_or_null_`, 156 `mem_or_null`, 125
`trusted_ptr_or_null_`, 17 `untrusted_btf_func_or_null`, 8 mixed.

## The 162 rows where a comparison happened at all

`pci_bus_alloc_resource` is the clean case:

```
76: (79) r1 = *(u64 *)(r7 +0)      ; R1=untrusted_ptr_or_null_list_head(id=104)
77: (1d) if r1 == r7 goto pc+11    ; compares against the *bus*, not NULL
```

The source's `list_for_each_entry` compares the head pointer against the list
head's address to detect the end of the list; it never compares against NULL.
So the pointer is NULL-checked by an equality with a non-NULL value only in
the loop-termination sense, and the verifier is right that a NULL could reach
the dereference: the field is nullable by the walk. **Not a verifier gap** —
the source genuinely does not exclude NULL there.

`pci_msix_can_alloc_dyn` is the other shape: the pointer comes from
`irq_domain + (idx ? 128 : 32)` and is dereferenced with no test at all.

So the honest reading of the "tested" column is: a comparison with a register
happened, not that a NULL test happened. **All 1,116 rows are source-untested
for NULL.**

## Why the pointer is nullable at all

Two distinct producers, both faithful:

1. A BTF field walk. The component path marks every walked pointer
   `PTR_MAYBE_NULL` on purpose (`verifier.c:9553-9566`: "Component pointer
   fields have no implicit non-NULL invariant. Until an image-wide writer fact
   is checked, every walked pointer is nullable"). `device->driver` is the
   example: `pnp_device_probe` reads it from `struct device` and dereferences
   without a test.
2. A `mem_or_null` argument of a Native prototype whose pointee is a byte
   extent (`blake2s_update(ptr %0, ptr %1, i64 %2)`: `%1` is nullable when
   `inlen` is 0).

Both are the source's fact. The refusal is therefore **correct**, and the
question is which relaxation is defensible. Nothing here is a lowering bug.

## One case is a different family wearing this label

`pnp_device_probe` (part of the 373-row untested group above, 480-byte entry
object) reads at a **negative** offset:

```
1: (79) r8 = *(u64 *)(r6 +104)   ; device->driver, untrusted, nullable
2:      call pnp_device_attach
5: (61) r1 = *(u32 *)(r8 -48)    ; pnp_driver.flags = driver - 64 + 16
```

`container_of(driver, struct pnp_driver, driver)` puts `pnp_driver.flags` at
`-48` from the `struct driver` pointer. Only 13 of the 1,116 rows read at a
negative offset, so this is a small sub-family, not the main story.

## What is not decided here

No rule is relaxed by this record. The candidate relaxations differ in what
they assume and each needs its own measurement:

- treat a walked pointer as non-NULL when the image's own writers are closed
  (an image-wide fact, not a per-function list);
- treat a byte-extent argument as non-NULL when its count is nonzero
  (`mem_or_null` with a positive count);
- for the `pnp_device_probe` shape, allow the read when the negative offset
  lands inside a member of the containing struct.

The count to beat is 1,116 rows, of which 954 would need an assumption about
NULL that the source does not make.