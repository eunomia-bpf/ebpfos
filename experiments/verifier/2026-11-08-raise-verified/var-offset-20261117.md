# 1,844 rows: a variable or a negative offset on a BTF pointer

Largest family with no fix. Census 917, classified from full logs.

| Sub-family | Rows | Where |
|---|---:|---|
| `invalid negative access: off=<0` | 1,076 | verifier.c:9305 (BTF pointer), 9568 (const map) |
| `invalid variable offset: var_off=(...)` | 768 | verifier.c:9293 |

Of the negative rows, **843 name an `untrusted_ptr_*`** and 233 a trusted one.

## The variable half is a read-only rule

`check_ptr_to_btf_access` admits a non-constant `var_off` only through one
branch (verifier.c:9251): `atype == BPF_READ`, a struct type, a non-alloc
pointer, `off >= 0`, `smin >= 0`, `umax <= t->size`, **and** a fixed-array
member whose element size divides the mask and whose extent covers
`smin..umax+size`. A write has no such path at all.

`blk_queue_flag_clear` (the sample in the histogram record) is exactly that
shape: `20: (db) r0 = atomic64_fetch_and((u64 *)(r3 +0), r0)` with
`R3 is ptr_request_queue invalid variable offset: off=0,
var_off=(0x0; 0x3ffffff8)`. `r3` came from `br = r2 & 536870904` - a mask the
source applied to index a bitfield word. The mask bounds the offset to a
8-byte-aligned range inside a 512-byte struct, but the branch above requires a
fixed-array member and this is a write.

## The negative half is a base choice

`bdev_free_inode`: `untrusted_ptr_inode`, then
`1: (79) r1 = *(u64 *)(r7 -640)` - a plain load at **-640**. The lowering
chose a base inside the object and emitted a negative displacement to an
earlier field. For an untrusted pointer the load is already a `BPF_PROBE_MEM`
whose fault yields zero, so the offset is as safe as any other - but
`check_ptr_to_btf_access` refuses `off < 0` before that.

## What a fix looks like, and what it costs

- Variable half: let a **write** use the same fixed-array branch, and let the
  branch accept an offset whose mask lies inside one array member (the check
  already computes `inside = (off + var_off.value - moff) & (bytes-1)`).
- Negative half: for `PTR_UNTRUSTED` only, allow a negative constant `off`
  when `off + size <= t->size` in magnitude, since the probe fixup guards it.

Neither is in the tree. Both need a Native image to measure, so they go after
922 like the rest.
