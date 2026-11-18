# The negative offset refused after option B already rewrote trust

Census 950, `invalid negative access`. 678 rows print that text; this record
is about the 587 of them whose log carries an option-B line **before** the
refusal.

## The 587

| rows | log before the refusal |
|---:|---|
| 372 | option B line, no earlier admission of any kind |
| 132 | option B line, and an earlier negative-offset admission |
| 83 | option B line, and an earlier outside-view admission |
| 82 | no option B line, no earlier admission |
| 9 | no option B line, an earlier admission |

`alternatives_smp_module_del` (object-0_1407.o) is the clean case:

```
22: (79) r1 = *(u64 *)(r1 +0)     ; R1=ptr_or_null_list_head(id=3)
23: (1d) if r1 == r2 goto pc+14   ; compares against the list head address
24: (79) r3 = *(u64 *)(r1 -48)
   func#0 relies on verifier option B; name='alternatives_smp_module_del'
   R1 is ptr_list_head invalid negative access: off=-48
```

`container_of(entry, struct module, list)` reads at `-48`, which is the normal
shape of `list_for_each_entry`. The refusal prints **after** the option-B
line, and `R1` is shown as `ptr_list_head` — no `PTR_UNTRUSTED`, no
`PTR_MAYBE_NULL`.

## The cause, and why it is narrower than it looks

`use_source_invariant()` (`verifier.c:9882`) clears `PTR_MAYBE_NULL |
PTR_UNTRUSTED` from the **register state** at a listed source coordinate and
adds `PTR_TRUSTED`. `check_mem_access` samples `probe_read = reg->type &
PTR_UNTRUSTED` **before** that call (`9949`), so `probe_read` itself is right.

What goes wrong is the negative branch's admission test, which reads
`reg->type` again (`9345`):

```c
if (!(probe_read || (reg->type & PTR_UNTRUSTED)) || ...)
        return -EACCES;                      /* "invalid negative access" */
```

After option B the second disjunct is false and `probe_read` is the only thing
keeping the branch alive. For `alternatives_smp_module_del` `probe_read` was
true (the entry pointer arrived `untrusted_ptr_module`), so the row must be
failing for a different reason: at insn 24 the register has been **replaced**
by the load at insn 22, whose type is `ptr_or_null_list_head` recorded with no
`PTR_UNTRUSTED` bit (the walk of a trusted `struct list_head *` yields an
ordinary pointer). So for this row the negative read arrives with a pointer
that was never untrusted, and `probe_read` is false — the refusal is correct
for it, unless a *field view* of the containing struct is what should admit it.

## What is measured and what is not

Measured: the split above, and that every one of the 587 prints the option-B
line before the refusal, so the refusal is evaluated on state option B already
rewrote. Not yet established: for how many of the 587 the register at the
refusal is the **same register instance** that carried the admission (where the
stale-state reading is the whole cause), and for how many, like
`alternatives_smp_module_del`, it was replaced by a load in between. That
split needs the register's last defining instruction per row and is the next
measurement, not a conclusion.

No rule is relaxed by this record.