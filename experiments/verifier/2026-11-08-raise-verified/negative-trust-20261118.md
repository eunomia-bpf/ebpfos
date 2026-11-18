# The negative-offset branch refused pointers it already trusted

Census 950 prints `invalid negative access` on 678 rows. The admission test at
that branch was

```c
if (!(probe_read || (reg->type & PTR_UNTRUSTED)) || ...)
```

so it admitted two things: a fault-guarded load (`probe_read`, sampled from
`PTR_UNTRUSTED` at access time) and, after the 11-18 change, option B's answer
for this instruction. It never tested `PTR_TRUSTED`.

## What the refused registers actually are

Grouped by the register's own logged state on the refused instruction (the
last `R<n>=<type>` line before the refusal, which is `reg_type_str` output and
therefore does carry the trust prefix, unlike the refusal sentence's hardcoded
`"ptr_%s"`):

| rows | refused register at the refusal | admitted by |
|---:|---|---|
| 558 | `trusted_*` | **PTR_TRUSTED (new)** |
| 64 | plain pointer, option-B line on this instruction | option B |
| 2 | plain pointer, option-B line on another instruction | nothing - still refused |
| 26 | plain pointer, no option-B line | nothing - still refused |
| 20 | `untrusted_*`, option-B line present | `PTR_UNTRUSTED` / option B |
| 8 | `untrusted_*` | `PTR_UNTRUSTED` |

So **558 of 678** refuse a register the verifier itself had marked
`PTR_TRUSTED`. The largest single types are `trusted_ptr_list_head` (126),
`trusted_ptr_inode` (118), `trusted_ptr_or_null_inode` (74),
`trusted_ptr_or_null_work_struct` (27), `trusted_ptr_or_null_callback_head`
(18), `trusted_ptr_device` (15), `trusted_ptr_work_struct` (14).

That is not a borderline case. The stock positive path dereferences a
`trusted_ptr_*` with **no probe at all**: `is_trusted_reg(reg) ||
is_rcu_reg(reg)` plus the inherited-trust flag is what sets `PTR_TRUSTED` at
`verifier.c:9508`, and a load through it is `BPF_MEM`, not `BPF_PROBE_MEM`.
The same pointer read at a negative offset - which is where
`container_of(entry, struct X, list)` and `hlist_entry` put the field - was
refused.

## The change

```c
- if (!(probe_read || (reg->type & PTR_UNTRUSTED)) || ...)
+ if (!(probe_read || source_invariant ||
+       (reg->type & (PTR_UNTRUSTED | PTR_TRUSTED))) || ...)
```

The rest of the branch is untouched: BPF_READ only, still refused for
allocation pointers, still falls back to option A when the BTF walk finds no
field at that offset.

## Coverage, and what stays refused

After the change, 650 of the 678 rows have an admission:

- 558 by `PTR_TRUSTED`;
- 64 by `source_invariant` (the option-B line is on the refused instruction
  itself; the plain pointer the registry shows is the state *after* option B
  cleared the untrusted bit and before trust was added);
- 28 were already admitted by `PTR_UNTRUSTED` and did not need this.

The 28 rows that stay refused split into two groups, both outside this rule:

- 26 rows carry a plain pointer and no option-B line at all. They are
  `hlist_for_each_entry` walks whose entry pointer arrives as a function
  parameter (`printk_late_init`'s `R7 = ptr_hlist_node` at `-40`,
  `elevator_find_get`'s `R9 = ptr_or_null_list_head` at `-32`). Nothing in the
  registry says the pointer is checked, so the refusal stands: this is the
  "source did not test it" family, the same one that makes the `_or_null_`
  group big.
- 2 rows have an option-B line on a *different* instruction with the register
  redefined in between, so the admission no longer applies to the pointer at
  the access.

Whether the 558-then-650 prediction holds is measured by the census, not by
this record: a replay of one representative object per type follows the
rebuild.