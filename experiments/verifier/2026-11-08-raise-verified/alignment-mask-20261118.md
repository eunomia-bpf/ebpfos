# An alignment mask on an address word: 248 rows, one rule

Census 934's `invalid mem access 'scalar'` family (1,516 rows) has one sub-shape
that is a single mechanism with a single criterion. **248 rows across 248
distinct functions** reach a field through an `AND` of an address word with a
constant, and the verifier refuses the load because it no longer knows the word
is an address.

## The shape

```
r7 = r12            ; R7 = scalar(id=1,umin=1)   <- an address word, option C/D
r7 &= -4            ; R7 = scalar(smax=0x7ffffffffffffffc, ...)
r1 = *(u64 *)(r7+8) ; R7 invalid mem access 'scalar'
```

`bpf_token_get_from_fd` (`kernel/bpf/token.c:220`) is the shortest example:
`fd_file(f)->private_data` masks the fd pointer with `& ~3`, because
`struct fd` keeps flags in the low bits. `rb_erase`/`rb_erase_cached` are
`rb_parent()` = `__rb_parent_color & ~3` (`include/linux/rbtree.h:26`).
`wrap_count`-style counters, `mas_wmb_replace`, `__flush_work`,
`__show_trace_log_lvl` are the same shape at other granularities.

## The masks are all `~(2^k - 1)`

| mask | rows |
|---|---:|
| `-4` (`~3`) | 157 |
| `-2` (`~1`) | 55 |
| `-8` (`~7`) | 22 |
| `-256` (`~255`) | 13 |
| `-4096` (`~4095`) | 1 |

Not one is a low-bit mask. The other AND shapes in the family (`& 1`, `& 2`,
`& 0xff`, `& 0xffff`) are *values* the kernel computes, and they stay values.

## The rule

`adjust_scalar_min_max_vals` kept `address_word` across `BPF_ADD` and
`BPF_SUB` only (`verifier.c:20955` before this change). It now also keeps it
across `BPF_AND` when the mask is `~(2^k - 1)`:

- the mask clears only bits below `k`, so every bit that places the address
  within its object survives; the result still names a field of the object
  the operand named — the same argument the `ADD` case already rests on;
- a mask of `0` or of all ones is excluded (the value is not an address);
- a mask that clears any higher bit can move the word to another object and
  stays a value.

That is a relaxation of one refusal, not a new check, and it adds nothing at
run time: the load is still a plain load with the same JIT code, and the
word's provenance is the same one the `ADD` case already relies on.

## What is not claimed

- The criterion is the mask's shape, not the field. A `& ~3` on a word that
  is *not* an address is unaffected, because the flag is only kept when the
  register already carried it.
- The 248 is a lower bound on what the rule can reach: an address word that a
  previous refusal stopped before the mask was never marked. The census
  measures the change.
