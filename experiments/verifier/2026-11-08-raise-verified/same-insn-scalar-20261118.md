# The same-insn pointer conflict: 545 rows, 312 of them an address word

Census 950's `same insn cannot be used with different pointers` family. All
rows from full diagnostics.

## Measured

| rows | conflicting types | option-A line in the log |
|---:|---|---|
| 312 | scalar vs pointer | yes |
| 82 | scalar vs pointer | no |
| 82 | pointer vs pointer | no |
| 69 | pointer vs pointer | yes |

The 394 scalar-vs-pointer rows are the ones with a cause: the same
instruction sees a walked BTF pointer on one visit and an address word on
another. Two shapes, both admitted by the same branch:

- `sg_free_table` (a load): the scalar side is the address word a load at
  that instruction returned, and the log carries the option-A line. 84 of the
  312 have the admission at the conflicting instruction itself; the rest
  within a few instructions of it.
- `apply_wqattrs_prepare` (a store: `*(u8 *)(r6 +92) = 1`): the scalar side
  is an address word used as a store destination, and no option-A line is
  printed because that branch's store path prints none. The 82 rows without
  the line are this shape.

The address-word branch at `verifier.c:10231` accepts both reads and writes
(`t == BPF_WRITE` falls through with nothing to mark), so it covers both.

## `sg_free_table` (object-0_1021.o), replayed on the current image

```
 1: (79) r7 = *(u64 *)(r6 +0)     ; R7=untrusted_ptr_or_null_scatterlist
 6: (bf) r1 = r7
 7: (79) r7 = *(u64 *)(r1 +4064)  ; beyond struct scatterlist; option A admits
                                   ; it, R7=scalar()
10: (57) r7 &= -4                  ; keeps the low-bit mask, still an address
12: (bf) r1 = r7
13: (26) if w8 > 0x80 goto pc-7    ; back edge to insn 7
 7: (79) r7 = *(u64 *)(r1 +4064)
R1 same insn cannot be used with different pointers
   (scalar vs untrusted_ptr_)
```

Insn 7 first reads through a walked `struct scatterlist *`; from the back
edge it reads through `r1 = (r7 & -4)`, the address word insn 7 itself
returned. Native performs one load in both visits. The verifier records the
source type per instruction (`insn_aux_data[].ptr_type`) to catch a program
that uses one insn with unrelated pointer kinds, and this pair is recorded as
a conflict.

## The change

`save_aux_ptr_type` keeps the pointer type when one side is `SCALAR_VALUE` in
a component. Facts that make this exact:

- A load's source reaches `save_aux_ptr_type` as `SCALAR_VALUE` only through
  `check_mem_access`'s address-word branch (`verifier.c:10231`), which is
  gated on `reg->address_word` and `ebpfos_component`. Every other scalar is
  still refused before the call, so a recorded scalar is an admitted address.
- The branch is restricted to `PTR_TO_MEM`/`PTR_TO_BTF_ID` on the pointer
  side. A `PTR_TO_CTX` load is rewritten by `convert_ctx_access` into a
  different instruction, so merging it with a scalar would change what fixups
  emits; those keep the stock rule.
- The recorded pointer type is what `fixups.c` needs to pick the load form.
  `probe_load` is checked before that switch (`fixups.c:968`), so whichever
  visit admitted the address word, the instruction becomes the same
  fault-handled load. Fault safety therefore does not depend on which visit
  recorded the type.

## Status

## Proven on the object

Job 954 rebuilt Native with the rule (image 5,018,624 B, 11:58:42). Replay of
`object-0_1021.o` (`sg_free_table`, census 950 `same insn cannot be used with
different pointers (scalar vs untrusted_`) on that image: **verified**,
`loader_rc` 0, no diagnostic, 57 instructions. The same object was rejected in
census 950 and its guest died in census 953.

The remaining 151 rows of the family are the ptr-vs-ptr half (82 unmatched, 69
with an option-A line), which the rule does not touch.