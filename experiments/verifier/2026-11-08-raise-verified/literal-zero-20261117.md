# The 146 literal-0 rows: the source keeps its null test; the BPF tests a copy

Census 917, the `scalar` base rows whose base is a **literal 0**
(`R<n>=0` printed, then a load or store through `R<n>+off`): **146** of the
1,384 in `scalar-base-20261117.md`. Functions include `kernfs_iop_rmdir`,
`dcache_readdir`, `btf_struct_access`, `btf_array_check_member`,
`rb_allocate_cpu_buffer`.

## The source and its IR both test the pointer

`dcache_readdir` (`fs/libfs.c:190`), the tail of the walk:

```c
while ((next = scan_positives(cursor, p, 1, next)) != NULL) {
	...
	p = &next->d_sib.next;
}
...
if (next)
	hlist_add_before(&cursor->d_sib, &next->d_sib);
dput(next);
```

`units/0_887/lowered.bc` after the pipeline, `llvm-dis-18`:

```llvm
._crit_edge:
  %.lcssa = phi ptr [ null, %27 ], [ %32, %.lr.ph ], [ null, %63 ]
  %.not.lcssa = phi i1 [ true, %27 ], [ %62, %.lr.ph ], [ %62, %63 ]
  ...
hlist_del_init.exit:
  br i1 %.not.lcssa, label %hlist_del_init.exit.split, label %.split
.split:
  %76 = getelementptr inbounds %struct.dentry, ptr %.lcssa, i64 0, i32 13, i32 1
```

The null test is **present** and guards the use: `%.lcssa` is used only
under `!%.not.lcssa`, exactly as the source says. So this is not a dropped
null test.

## The BPF tests a boolean copy instead

Verifier log for the same function (census 917):

```
128: (54) w6 &= 1                     ; R6=scalar(smax=1,var_off=(0x0; 0x1))
129: (16) if w6 == 0x0 goto pc+3 133: R7=0 ...
133: (79) r1 = *(u64 *)(r7 +160)
R7 invalid mem access 'scalar'
```

Two facts:

1. `R7=0` at instruction 133 — the phi merge left the **null arm's value** in
   the register that the taken path dereferences.
2. The guard is `w6`, a boolean, not `R7`. The verifier therefore cannot
   correlate "w6 != 0" with "R7 != 0", and at the merge point `R7` carries
   `0` from the `%27` arm (`%.lcssa = phi ptr [ null, %27 ], ...`).

Native is correct here: at runtime the path that reaches `*(r7+160)` has
`r7 = next != NULL`, because the same comparison produced `w6`. The BPF lost
the *identity* between the tested value and the dereferenced value when the
phi was materialised through a boolean.

`kernfs_iop_rmdir` is the same shape one step earlier:

```
0: (b7) r7 = 0                        ; kn = NULL
2: (15) if r1 == 0x0 goto pc+1        ; tests scops, not kn
15: (79) r2 = *(u64 *)(r7 +8)
```

## What a fix has to do

Keep the tested value and the dereferenced value in one register across the
merge: either materialise the comparison on the pointer register itself
(`if r7 == 0 goto`) instead of on a boolean copy, or re-derive the pointer
under the guard. That is a `tools/componentizer/whole_kernel/bpf_codegen.cpp`
matter, not a verifier rule: the verifier's own state is correct for the
program it was given.

This is the fifth scalar-base shape's cause, and it also explains why the
`_or_null` family (1,296 rows, `ptr-or-null-20261117.md`) is large: the same
lowering choice leaves a `_or_null` pointer dereferenced without the source's
test in the register the verifier sees.

## Status

Not changed. Recorded with the IR proof that the source and the lowered IR
both keep the test, so a future fix is aimed at codegen and no verifier
relaxation is implied.
