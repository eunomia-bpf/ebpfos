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
digit. Both are `S32_MIN` times the scale factor in the log (`*= 72`,
`<<= 3`). So the offending `smin` is not a measured value: it is the
**lower end of the widened range** produced by `coerce_reg_to_size_sx`
(verifier.c:8786), which delegates to `set_sext64_default_val` (:8806):

```c
reg->smin_value = reg->s32_min_value = S32_MIN;
reg->smax_value = reg->s32_max_value = S32_MAX;
reg->umin_value = reg->u32_min_value = 0;
reg->umax_value = U64_MAX;
```

The question a fix must answer is whether `[S32_MIN, S32_MAX]` is *exact*
for the operand or merely conservative. It is exact when the operand's
`umax > S32_MAX`: sign-extending `0x80000000` gives `-2^31`, so the
extended range really does reach `S32_MIN`.

Measured split of the 292 rows at the cast:

| Shape at the `(s32)` cast | Rows | Is `[S32_MIN,S32_MAX]` exact? |
|---|---:|---|
| operand `umax > S32_MAX` | 73 | **yes** |
| operand `umax <= S32_MAX` | 0 | no — could be tightened |
| operand bounds not printed on that line | 124 | unknown |
| no cast at all: `(81)` signed 32-bit **load** | 95 | n/a — the value is genuinely signed |

So a tightening of `coerce_reg_to_size_sx` would fix **none** of the rows
whose operand bounds the log shows: every one of the 73 printed operands
already exceeds `S32_MAX`. The other 95 rows are a `(81)` sign-extending
load, where a negative index is real; 124 print no operand state, so nothing
about their exactness is established.

An earlier draft of this section claimed the fix was to keep `smin = 0` when
the upper 32 bits are zero. That is wrong: with `umax = 0xffffffff`,
`sext(0x80000000) = -2^31` is inside the operand's range, so `S32_MIN` is
reached and the current bound is exact. Corrected here before acting on it.

## What a fix would have to be

Two different claims, neither a bound tightening:

1. **The scaled index cannot exceed the object** (73 + 124 rows): the test
   `smin <= -BPF_MAX_VAR_OFF` (:19347) is a sanity cap on a variable offset,
   not a memory test. For a component the native arithmetic used the full
   64-bit wrap; admitting it means accepting that the *object* bounds hold it,
   which is a relaxation, and `BPF_MAX_VAR_OFF` is where the design's
   verifier-scope options live.
2. **A sign-extending load's index is non-negative** (95 rows): the source
   index is `unsigned` (`pages[pg]`, `mpc_ioapic_ver(apic)`) and the load
   was `(s32)` because the C type was `int`. That is a source-type fact the
   IR lost, so it belongs to the compiler if anywhere.

## Status

Nothing changed. The family is the second-largest `math`-class refusal in
this census, and its two halves need different kinds of change — a scope
relaxation for the offset cap, a source-type fact for the signed load — so
neither is a bound tightening as first assumed.
