# `struct fd` through a helper: 53 rows of `invalid mem access 'scalar'`

Census `raw/verified-census-20261117T122029Z` batches 000-011. Of the 506
`invalid mem access 'scalar'` rows whose log does **not** carry the option-A
line, 44 follow `fdget#83637` and 9 `fdget_pos#83638`.

## Shape

```c
struct fd { unsigned long word; };                 /* include/linux/file.h:38 */
#define fd_file(f) ((struct file *)((f).word & ~(FDPUT_FPUT|FDPUT_POS_UNLOCK)))
```

`CLASS(fd, f)(fs_fd)` makes `f` a `struct fd` by value, so its lowering is a
plain `unsigned long`: `fdget` returns an integer, and `fd_file(f)` is
`word & -4` followed by a dereference (`__x64_sys_fsmount`, `namespace.c:4474`:
`62: r6 &= -4` then `63: r1 = *(u64 *)(r6 + 8)`).

The verifier sees a scalar. The `struct file *` type exists only in the C
cast, which leaves no trace in BPF once the pointer is stored in an integer
word. Native dereferenced the same address.

## Why the verifier cannot recover it

Nothing at the dereference tells the verifier the scalar is an address: it is
the bitwise AND of a helper result. This is the same category as
`container_of` through a list member - the type lives in source syntax the
lowering drops - and is recorded as lowering work, not a relaxation.

One relaxation would cover it and the address-word family together: a full
word a compiled definition read from kernel memory, or a helper returned as a
typed pointer and later masked, is an address the kernel supplied. That is
option A's argument; the gap is that option A only fires inside
`check_mem_access` on a **pointer** read, not on a helper's integer return.
