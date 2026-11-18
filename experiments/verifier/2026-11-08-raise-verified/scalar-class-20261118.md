# `invalid mem access 'scalar'`: 1,435 rows, split by how the word lost its address

The largest remaining refusal class in census 950. Every row is a load or
store through a register the verifier holds as `SCALAR_VALUE`. The class is
not one family: the rows differ in whether an address-word rule already
admitted the word and something later dropped it.

## Measured (census 950, full diagnostics)

| rows | what the row's log carries |
|---:|---|
| 800 | no option-A or option-B line at all |
| 407 | option B only |
| 228 | **option A admitted a word, and the refusal is later** |

So 228 rows are the interesting subset: the verifier already accepted a word
as an address somewhere earlier in the same function, and the row still ends
at "invalid mem access 'scalar'". Those are candidate generic gaps in the
propagation of the `address_word` fact, not gaps in admission.

## Shape of the 228

`path_name` is representative (object-0_22691.o):

```
40: (79) r3 = *(u64 *)(r2 +0)     ; descend into kref, beyond it
   access beyond struct kref at off 0 size 8
   relies on verifier option A: probe-safe scalar read outside a BTF field view
41: R2=trusted_ptr_aa_label(id=3) R3=scalar()
41: (79) r3 = *(u64 *)(r3 +80)    ; the address is dereferenced, and works
...
   the loop returns to insn 40 with r2 = trusted_ptr_aa_label(imm=8)
40: (79) r3 = *(u64 *)(r2 +0)     ; R3=scalar(), and no option-A line
41: (79) r3 = *(u64 *)(r3 +80)    ; refused
R3 invalid mem access 'scalar'
```

The first visit admits the word and the dereference succeeds. On the loop's
second visit to the same instruction the value is still a scalar, but the
address mark is gone, and no admission line is printed — so the second visit
took a different branch of `check_ptr_to_btf_access` (a field view rather than
an outside-view read) and that branch did not mark the value.

That is a statement about this one row, not yet about the family: the second
visit's branch still has to be identified for each of the 228. What is
measured is the split above and this row's exact instruction trace.

The 228 split by how many option-A lines precede the refusal: 121 have one,
60 have two, 47 have three or more. A row with several admissions is one where
the word passed the rule repeatedly and the failing access is somewhere after
all of them, which is a different shape from `path_name`'s second visit. The
family is therefore not uniform, and the first work item is to separate the
one-admission rows (121, the closest to `path_name`) from the rest.

## The other large shapes, by the refused register's producing opcode

| rows | producing instruction |
|---:|---|
| 476 | `r += r` (an index added to an address, e.g. `virtblk_add_req_batch`: `r5 = r1(0) + r2(4064)` then `*(u64 *)(r5 +0)`) |
| 291 | `r = r` (a 64-bit copy of an address word) |
| 166 | a `call` result |
| 120 | no visible definition in the printed window |
| 87 | `r = *(u64 *)` |
| 62 | `r = 28` (an immediate) |

The 476 row is `for_each_sg`-style iteration: `sg = (struct scatterlist *)r1
+ i * 32`, where `r1` is `sgt->sgl` loaded as an address word and the index is
a runtime scalar. `address` propagation through `BPF_ADD` keeps the mark when
the destination is already a word (`adjust_scalar_min_max_vals`), so the loss
must be at the load that produced `r1`, not at the add — `r1=0` in that log
means the load itself was not marked.

## Not decided

No rule is relaxed here. The 228 subset is the one to explain first, because
those rows prove the verifier already had the fact and then dropped it;
explaining them costs no new assumption about what a word means, which is why
they are preferable to the 800 that never got a mark.