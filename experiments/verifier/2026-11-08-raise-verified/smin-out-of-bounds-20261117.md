# 292 rows: a signed 32-bit index scaled into a 64-bit offset

Census 934, batches 000–009. Family
`value -<n> makes <type> pointer be out of bounds` — **292 rows**, up from
235 in the same 917 batches.

Split by the base's type and the sign of the printed value:

| Base type | Rows |
|---|---:|
| `rdonly_mem` | 90 |
| `trusted_ptr_<t>` | 49 |
| `mem` | 40 |
| `percpu_ptr_<t>` | 29 |
| `ptr_<t>` | 27 |
| `mem_or_null` | 26 |
| other | 31 |

Every printed value is negative (`-17179869184`, `-154618822656`, …).

## The shape

```
; __eoi_ioapic_pin
2: (bc) w1 = w6                     ; R1=scalar(id=2,smin=0,smax=0xffffffff)
3: (bf) r2 = (s32)r1                ; R2=scalar(smin=0xffffffff80000000,smax=0x7fffffff)
4: (27) r2 *= 72                    ; R2=scalar(smin=0xffffffdc00000000,smax=0x23ffffffb8)
5: (18) r1 = 0xffffffff8248cd50     ; R1=rdonly_mem(sz=9216)
7: (0f) r1 += r2
value -154618822656 makes rdonly_mem pointer be out of bounds
```

```
; bts_buffer_setup_aux, bts.c:118
112: (bf) r1 = (s32)r9              ; R1=scalar(smin=0xffffffff80000000,smax=0x7fffffff)
113: (67) r1 <<= 3                   ; R1=scalar(smin=0xfffffffc00000000,smax=0x3fffffff8)
115: (0f) r2 += r1                  ; R2=mem(sz=8)
```

An **unsigned** 32-bit index (`smax=0xffffffff`) is sign-extended
(`(s32)r1`), then scaled (`*= 72`, `<<= 3`). The sign extension makes the
64-bit `smin` negative — `-15.4e10` and `-1.7e10` — which trips
`check_reg_sane_offset_scalar` (verifier.c:19347): `smin <= -BPF_MAX_VAR_OFF`
(`BPF_MAX_VAR_OFF = 1<<29`).

At runtime the value is positive: the index came from an `unsigned` source,
so `smin=0` before the cast, and the `(s32)` cast is the compiler's way to
reach the 32-bit multiply's operand width, not a signed index. The verifier
keeps the *signed* interpretation because `(s32)` on a scalar with
`smax=0xffffffff` yields `smin=0xffffffff80000000`.

## Why it grew

235 → 292 is +57, and 143 functions appear that had no such row in 917. Two
reasons, both from this base:

1. Loads that the per-cpu and `mem_or_null` contracts used to refuse now
   verify far enough to build such an index.
2. `smin`/`smax` tracking through `(s32)` on a value whose upper 32 bits are
   known-zero: `smax=0xffffffff` now propagates, where an earlier base
   dropped to `scalar()` (and was refused by the unbounded-min test instead —
   that family fell 199 + 73 + 65 = 337 rows in the same slice).

So part of this population is the same loads showing up under a later,
narrower refusal.

## The printed value is the widened bound, exactly

`-154618822656 = -(1<<31) * 72` and `-17179869184 = -(1<<31) * 8`, to the
digit. Both are `S32_MIN` times the scale factor the log shows (`*= 72`,
`<<= 3`). So the offending `smin` is not a measured value at all: it is
`set_sext64_default_val(reg, 4)` — verifier.c:8806 — which assigns

```c
reg->smin_value = reg->s32_min_value = S32_MIN;
reg->smax_value = reg->s32_max_value = S32_MAX;
reg->umin_value = reg->u32_min_value = 0;
reg->umax_value = U64_MAX;
reg->var_off = tnum_unknown;
```

`coerce_reg_to_size_sx` (verifier.c:8786) reaches that `out:` whenever
`top_smax_value != top_smin_value`, i.e. whenever the operand's bounds do not
share their high 32 bits. For `smax=0xffffffff, smin=0` they do not (top
words `0xffffffff` vs `0`), so a **zero-based unsigned** index is widened to
`[S32_MIN, S32_MAX]` — a range that includes every negative number the test
then rejects.

The precise fix is therefore inside `coerce_reg_to_size_sx`: when the
operand's upper 32 bits are known zero (`umax <= U32_MAX`), the sign
extension cannot produce a negative value, and
`[0, S32_MAX]`/`[0, u32_max]` is exact. That is a tighter bound, not a
relaxed test, and it removes the whole 292-row family without touching
`check_reg_sane_offset_scalar`.

## Candidate fix and its cost

The test is a **sanity bound on the offset**, not a memory test:
`BPF_MAX_VAR_OFF` caps a variable offset at 512 MB. For a component the
native function's own arithmetic used the full 64-bit wrap, so the honest
question is whether the scaled index stays inside the object.

Two shapes:

- `(s32)` then scale (all 292): the operands' *unsigned* bounds are known
  (`smin=0`, `smax=0xffffffff` before the cast), so `reg_bounds_sync` can
  keep `smin=0` when the source's upper half is zero. That is a bounds
  improvement, not a relaxation, and it would leave this test untouched.
- A genuinely negative index — none seen in this cohort.

## Status

Nothing changed. Recorded because the family is now the second-largest
`math`-class refusal in the census and the fix candidate (a bounds
improvement in `(s32)` on a zero-extended scalar) is a different kind of
change from the refusals already relaxed.
