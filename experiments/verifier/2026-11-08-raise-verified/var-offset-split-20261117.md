# The variable-offset family: 739 loads, 559 reads

Census 917, full-log classification of
`R<n> is ptr_<t> invalid variable offset: off=<d>, var_off=(...)`.

The diagnostic prints `ptr_<t>` from `btf_name_by_offset(t)`, so the printed
name carries no trust; the register's own state line does. Split by that and
by the failing instruction's opcode:

| Failing instruction | untrusted base | trusted base | plain | rows |
|---|---:|---:|---:|---:|
| load (`0x61/69/71/79`) | 318 | 203 | 38 | **559** |
| store (`0x63/6b/73/7b`) | 48 | 48 | 7 | **103** |
| store-imm (`0x62/6a/72/7a`) | 7 | 10 | 0 | **21** |
| atomic (`0xdb`) | 29 | 10 | 4 | **43** |
| sign-ext load (`0x81/89/91`), `0x85`, `0xc3` | 4 | 4 | 1 | 9 |
| **total** | | | | **739** |

661 of 739 have `var_off.mask & 7 == 0` (byte-aligned), 8 have a negative
`off`. Beats: the mask's bit length spans 6–40 bits, e.g.
`var_off=(0x0; 0x3ffffff8)` for a 29-bit mask.

## Why a read still fails

The fixed-array branch (verifier.c:9282) already admits `BPF_READ` with a
non-constant `var_off`. Its conditions, in order:

1. `!type_is_alloc(reg->type) && btf_type_is_struct(t)`;
2. `off >= 0 && reg->smin_value >= 0 && reg->umax_value <= t->size`;
3. a member of an array type whose element size is a power of two and whose
   `var_off.mask` is aligned to it;
4. `off + smin >= moff` and `off + umax + size <= end`;
5. `inner + size <= bytes`.

`bpf_percpu_array_update` fails on (2): the base is built from a
map-value-derived index and `umax_value` saturates at `0x7fffffff0`, far
beyond `t->size`. `mark_reg_stack_read` fails the same way with
`umax=0x7fffffff8`. So the read gate is not the blocker for the largest
sub-shape: the *bounds the verifier can prove* are.

## Two shapes that would need different work

- **Bounded inner index into a fixed array** (a real array access with a
  clamped index) — fits the existing branch; if any of these still fail, one
  of conditions 3–5 rejects them and the log names which.
- **An unbounded upper bound on a struct-typed base**
  (`bpf_percpu_array_update`, `mark_reg_stack_read`) — the base's `umax` is
  a full 64-bit mask, so no byte offset is provable. This is the 193-row
  "unbounded mem" family's sibling and needs the same decision: accept a
  probe-safe scalar, or leave it.

## Not changed

No verifier edit yet. The 103 writes are the shape the old note described
(the fixed-array branch requires `atype == BPF_READ`); before relaxing that,
the read half must be shown to fit the branch, which the numbers above say
it mostly does not.
