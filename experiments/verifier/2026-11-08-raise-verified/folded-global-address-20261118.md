# A global pointer's address folded to a constant before lowering

Not a verifier family. This one stops the verifier before it can judge
anything, and the cause is in the IR the compiler produced, not in the check
that reports it. It is recorded here because it explains 958 of census 950's
1,435 `invalid mem access 'scalar'` rows, and because the fix belongs to the
lowering lane, not to a rule.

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

`virtblk_add_req_batch` (object-0_1285.o) is the same family from the
arithmetic side: `r5 = r1; r5 += r2` where `R1=0`, so a pointer copied from a
zero immediate is offset and then dereferenced.

## What to check first

The address 28 is not a kernel virtual address and not `__read_mostly`'s
offset; it is small enough to be a **section-relative offset that lost its
base**. `ucode_patch_late` is in `.data..read_mostly`, and a unit that sees
the symbol but not the section base can fold `&p->field` to `field`'s offset.
That is a hypothesis to test in the lowering lane, against
`units/0_110/kernel-globals.json` (which reports only `{"stage": "ready"}`,
`error: ""`) and the unit's `codegen.stamp`.

## Why it is not a verifier rule

A verifier that admitted `*(u32 *)(28)` would admit any constant, including
ones the source never meant as addresses. The address has to arrive with a
type, which is the lowering's job. No rule is relaxed for this family.