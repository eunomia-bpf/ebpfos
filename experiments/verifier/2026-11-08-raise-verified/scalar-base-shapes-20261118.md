# The 1,516-row `invalid mem access 'scalar'` family, by the base of the refused register

Census 934's largest family is `R<n> invalid mem access 'scalar'`, **1,516
rows**. The refusal is one line; what differs is what the register held when
the access was attempted. This record splits it by the register's own printed
range at the refusing instruction, so each shape's fix can be judged
separately.

| rows | base at the refusal | what it means |
|---:|---|---|
| 582 | `scalar(id=N)` | a value from a helper or a call result, still unidentified |
| 387 | `scalar()` | a value with no range at all: entry argument, or a load the verifier forgot |
| 107 | no printed form | the register's last print is a pointer, so the refusal is on a later copy |
| 101 | `scalar(smax=0x7ffffffffffffffc,umax=0xffffffff…)` | a widened 32-bit positive value |
| 100 | `scalar(umin=1)` | a non-zero scalar with no upper bound |
| 36 | `scalar(smax=0x7fff…fc,umin=1,…)` | widened and non-zero |
| 35 | `scalar(smax=0xfffffffffffffffe,umax=0xffffffff…)` | the `-2` widened form |
| 28 | `scalar(smin=0,smax=umax=umax32=0xffffffff)` | a 32-bit value in a 64-bit field |
| 20 | `scalar(smin=smin32=0,smax=umax=smax32=umax32=0xffffffff)` | the same, printed both widths |
| 19 | `scalar(smax=0xfffffffffffffffe,umin=1,…)` | widened, non-zero |
| 101 | others | |

## 588 of them come from an 8-byte load

Cross-referencing the refusing register against the last instruction that
wrote it: **588 rows** obtain it from `rN = *(u64 *)(...)`. Two sub-shapes:

- 171 where the load's own print already shows a scalar
  (`R1=8 R10=fp0 fp-168=8` — a stack slot holding a literal), so the value is
  a number the compiler materialised, and the dereference is a source cast.
- The rest where the load's print shows a pointer type
  (`R7=untrusted_ptr_or_null_pci_dev`), so the value was a pointer field and
  a later copy lost the type.

This is the same mechanism `81363b4c8` addresses for the negative-offset
branch: a full word read from kernel memory outside every field view is an
address, and the positive path already marks it (`verifier.c:9589`). The
negative branch was missing the mark and is now fixed.

## What this does not say

- The shapes are **not** one fix. `scalar(id=N)` needs the helper's own
  return contract; `scalar()` from an entry argument needs the prototype's
  argument type; the widened 32-bit forms need the range arithmetic. Grouping
  them would repeat the per-function fixing the rules forbid.
- A count of rows per shape is not a count of rows fixed by a change to that
  shape: a row can change shape when an earlier refusal goes away, which is
  exactly what `part_inflight_show` did (negative offset -> `scalar()`).
