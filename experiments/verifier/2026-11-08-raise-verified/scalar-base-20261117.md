# 1,384 rows dereference a scalar base: five shapes, none of them one rule

Census 917, full-log classification of every `R<n> invalid mem access
'scalar'` verdict (2,691 rows of `invalid mem access` total: 1,384 scalar,
1,296 may-be-null, 10 untrusted pointer, 1 btf_func).

Split by the state the log prints for the register named in the memory
operand at the failing instruction:

| Base state | Rows | Shape |
|---|---:|---|
| `scalar()` | 519 | a value read out of kernel memory, never an address |
| bounded scalar (`smin`/`umin`) | 329 | a small integer used as an address |
| `scalar(id=N)` | 197 | the same-value chain (`bf`/`add`) of such a value |
| `scalar(smax=0x7f…)` | 137 | a masked word (`and -4`, byte-scratch clear) |
| literal `0` (or a small constant) | 146 + ~30 | a pointer field that was NULL, plus a displacement |
| everything else | ~26 | `-1`, `4095`, `48`, `ptr_zone()`, … |
| **total** | **1,384** | |

Instruction mix: loads 1,173 (u64 730, u32 260, u8 127, u16 51, narrow-signed 5),
stores 204, atomics 7.

## Worked examples

```
; kernfs_iop_rmdir, kernfs-internal.h:77
0: (b7) r7 = 0                      ; R7=0        <- kn pointer initialised to NULL
2: (15) if r1 == 0x0 goto pc+1      ; scops == NULL short circuit
15: (79) r2 = *(u64 *)(r7 +8)       ; reached with R7=0 on the other branch
R7 invalid mem access 'scalar'
```
The lowering dropped the branch's null test on `r7` — instruction 2 tests
`r1` (`scops`), not `r7` (`kn`), and the source's `kernfs_dentry_node()`
result went to a path where the compiler had proved it non-NULL.

```
; kmem_cache_return_sheaf, slub.c:5067
31: (79) r0 = *(u64 *)(r0 +0)      ; R0=scalar()   <- value read out of a percpu word
32: (79) r1 = *(u64 *)(r8 +0)      ; R1=scalar()
33: (0f) r0 += r1                  ; R0=scalar()
34: (72) *(u8 *)(r0 +0) = 1        ; store through the sum
R0 invalid mem access 'scalar'
```
A kernel address read out of memory, added to another, then stored through.
The native function did exactly this; the verifier has no way to know the
sum is an address, because neither operand carried `address_word` (the source
that would set it is a helper call's return, not an option-A read).

## Why this is not one relaxation

Four of the five shapes would each need a different rule:

1. **`scalar()` from a helper's return** (519): the helper's result is an
   address; only the helper contract can say so. This is the
   `bpf_per_cpu_ptr`-family contract the workstream already has for `_or_null`
   arguments, not a verifier relaxation.
2. **Bounded scalar as an address** (329): the value has a proven range, so
   a range test is possible, but Native ran no test.
3. **`scalar(id=N)`** (197): a chain of copies of one of the above; fixing
   the producer fixes the chain.
4. **Literal 0 plus a displacement** (146): the field was NULL and the
   source dereferenced it — a genuine lowering defect (a dropped null test),
   fixable where the address is formed.
5. **Masked word** (137): `r0 &= -4` then dereference — a page-aligned
   address; needs the mask to be recognised as alignment, not as a bound.

Recorded to keep the family counted honestly: `check_mem_access`'s last
`else` (verifier.c:10222) prints one message for all five.

## Status

Nothing changed. The `address_word` path (verifier.c:10193) already admits a
scalar base **set by an option-A read**; these 1,384 rows are bases the
option-A rule does not cover, and the two candidate producers (a helper's
address return, a dropped null test) live in the compiler, not the verifier.
