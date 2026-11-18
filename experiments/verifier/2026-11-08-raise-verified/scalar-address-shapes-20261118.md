# Two ways an address arrives as a scalar

`invalid mem access 'scalar'` has 1,435 rows in census 950. 958 of them have
a refused register that never held a pointer type anywhere in the log, and
that group has **two** causes with different owners. One is the compiler's (a
global's address arrives as a constant); the other is the verifier's (the
field walk trusts the base register's type over the constant offset). This
record separates them.

## The trace

`stage_microcode`, census 950 `rejected`, object `object-0_110.o`, batch-000:

```
Validating stage_microcode() func#0...
0: R10=fp0 R11=fp-112 R14=fp-128
;  @ intel.c:641
0: (b7) r1 = 28                       ; R1=28
;  @ intel.c:115
1: (61) r1 = *(u32 *)(r1 +0)
R1 invalid mem access 'scalar'
```

Two instructions, and the second dereferences the first as a pointer. The
value is the literal 28.

## Where 28 comes from

`arch/x86/kernel/cpu/microcode/intel.c:641` is `stage_microcode`'s first
statement, which calls `get_totalsize(&ucode_patch_late->hdr)`. The global
(`intel.c:73`) is

```c
static struct microcode_intel *ucode_patch_late __read_mostly;
```

a pointer. In `units/0_110/source.bc` - the compiler's own output, before any
of this workspace's lowering - the function already reads:

```llvm
%2 = load i32, ptr inttoptr (i64 28 to ptr), align 4, !dbg !1949
%3 = load i32, ptr inttoptr (i64 32 to ptr), align 32, !dbg !1951
```

`!dbg !1949` resolves to `intel.c:641`. So the address `&ucode_patch_late->hdr`
is the constant 28 in the bitcode, and `@ucode_patch_late` does not exist as a
global at all (`grep ucode_patch_late source.bc` finds only debug metadata;
the globals list has `@cpu_info` and `@fetch_next_offset.__already_done` but
nothing named for this symbol). `units/0_110/lowered.bc` keeps the same
`inttoptr (i64 28 to ptr)`, so the lowering is faithful; the constant was
there first.

## Why this matters for the census

The program is not wrong about anything; it reads two words at addresses 28 and
32. Every such unit refuses at its first dereference of the folded address, so
the family it belongs to is decided by the compiler, not by the verifier. 958
of the 1,435 `invalid mem access 'scalar'` rows have a refused register that
never held a pointer type anywhere in the log, which is the signature of this
shape: the pointer was a constant from the start.

`virtblk_add_req_batch` (object-0_1285.o) is a different cause in the same
family, and it is **not** a lowering defect. At insns 24 and 26 the log reads
`r7 = *(u32 *)(r8 +292)` and `r1 = *(u64 *)(r8 +280)` with
`R8=untrusted_ptr_request`, and the source lines are `sg_pool.c:87`
(`table->orig_nents`) and `scatterlist.c:205` (`table->sgl`).

Those offsets are right for the object being read. `blk_mq_rq_to_pdu(rq)` is
`rq + 1`, `struct request` is 240 bytes, and `struct virtblk_req` has
`sg_table` at offset 40 (`pahole -F btf -C virtblk_req` on this image:
`out_hdr` 0, `in_hdr` 16, `in_hdr_len` 32, `sg_table` 40, `sg[]` 56). So
`&vbr->sg_table` **is** `rq + 280`, and `sg_table.orig_nents` is `rq + 292`.
The lowering kept the base as `request *` and the constant offset, which is a
faithful description of the address.

The verifier is what misreads it: the BTF field walk starts from the base
register's type, so a `request *` at offset 280 is past `sizeof(struct
request)` = 240, finds no field, and option A calls the read "probe-safe
scalar". The scalar then flows into `sg_next`'s arithmetic and insn 40
dereferences `r5 = scalar(id=8+32)`.

## What to check first for the compiler shape

The address 28 is not a kernel virtual address and not `__read_mostly`'s
offset; it is small enough to be a **section-relative offset that lost its
base**. `ucode_patch_late` is in `.data..read_mostly`, and a unit that sees
the symbol but not the section base can fold `&p->field` to `field`'s offset.
That is a hypothesis to test in the lowering lane, against
`units/0_110/kernel-globals.json` (which reports only `{"stage": "ready"}`,
`error: ""`) and the unit's `codegen.stamp`.

## Two causes, one family

| shape | rows | where the fault is |
|---|---:|---|
| base type kept at the caller's type across a constant add | **98** (`beyond struct` then a scalar refusal) | the verifier's field walk |
| folded global address (`inttoptr (i64 28)`) | the rest of 958 (876 have no option-A line at all) | the compiler, before lowering |

## Why the constant-address shape is not a verifier rule

A verifier that admitted `*(u32 *)(28)` would admit any constant, including
ones the source never meant as addresses. The address has to arrive with a
type, which is the lowering's job. No rule is relaxed for that shape.

The base-type shape is a verifier question - a read whose base type and
constant offset name a field of a *different* type - and it is measured: 98
rows carry the `access beyond struct ... at off N` line before their scalar
refusal, which is the mark option A prints when it looked for a field and
found none. The other 876 rows of the 958 have no option-A line at all, so the
read never reached a field walk: they are the constant-address shape.

Inside the 98 the named types say what the shape is:

| rows | base type at the refusal | reading |
|---:|---|---|
| 64 | `bpf_mprog_entry` at 520..1560, step 8 | an array walked past its struct (`tcx_uninstall`) |
| 27 | `rb_node` at 0 | `container_of`, so the member pointer is the base |
| 18 | `virtio_device` at 832 | same as `virtblk`: base type kept across a constant add |
| 14 | `list_head` at 0 | `container_of` |
| 12 | `kref` at 0 | `container_of` |
| 11 | `bpf_prog` at 64, `sock` at 704/832/1472, ... | base type kept across a constant add |

The two readings inside the 98 are different rules: `container_of` means the
base pointer *is* the member and the object starts at a negative offset, which
is the family the negative-offset rule already addresses from the read side;
an array walk past its struct means the base type is a single element and the
offset names the next one.

Neither is relaxed here. Which of them a rule should admit, and with what
fault guarantee, is the next choice; the 27+14+12 `container_of` rows are the
cheapest to argue because the object they belong to is the one the -48/-32
reads in the negative-offset family already reach.