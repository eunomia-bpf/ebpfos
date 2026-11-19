# The `uninit-slot` form that survives compilation

`uninit-slot`'s candidate came out 58 instructions against the image's 66 with
no `0x5a5a5a5a` sentinel, so its injected read was compiled away. The cause is
the tree's own compile line: `build/mm/.filemap.o.cmd` carries
`-ftrivial-auto-var-init=zero` (from `CONFIG_INIT_STACK_ALL_ZERO=y`,
`kernel.config:1855`), so every local slot is written with zero before it is
read. A plain C local therefore cannot be read uninitialised in this
configuration, and `volatile` keeps the load while keeping the store. The
disassembly of the volatile attempt shows it: `*(u64 *)(r10 - 0x40) = 0x0`
at instruction 21, the load at 22.

The form that works makes the slot an asm output, so the compiler drops its
own zero store:

```c
unsigned long mark;
asm volatile("" : "+m"(mark));
unsigned long before = mark;
```

## The two forms as built

Build: `versions.py --agent-source <source> --holder function:filemap_get_entry`
into `raw/components/case2-uninit-asm-filemap` (asm) and
`raw/components/case2-uninit-volatile-filemap` (volatile).

| build | baseline instr | candidate instr | slot written before read | read present |
|---|---:|---:|---|---|
| `uninit-slot` (as measured, 1509) | 66 | 58 | yes, folded entirely | no |
| `uninit-volatile-filemap` | 63 | 64 | yes (`r10 - 0x40`, insn 21) | yes |
| `uninit-asm-filemap` | 63 | 55 | **no store to `r10 - 0x20`** | yes, insn 21 |

The asm form's read is `r1 = *(u64 *)(r10 - 0x20)` with no write to that slot
anywhere in the body, which is the verifier's "invalid read from stack".

## Measured: the asm form is ACCEPTED, and the disassembly says why

Run `case2-v-uninit-asm-20261119-dry` (rehearsal, the real `scoped.py` call
since the script has no `--dry-run`): both phases `loader_rc 0`,
`linked_entries 1`, `restored_entries 1`, `refused 0`, and the guest's own
loader line reads `loaded filemap_get_entry verified 11 446` with
`{"verified":1,"trusted":0}`. The body was **admitted as verified**, not
refused.

The reason is visible in the disassembly, and it is not the one my earlier
reading predicted. The slot I read at instruction 21 (`*(u64 *)(r10 - 0x20)`)
is written at instruction 12 (`*(u64 *)(r10 - 0x20) = 0x3`, the
`xas_reset` store) on the path that reaches it. Taking `mark` as an asm output
made the compiler drop its own zero store, but it then reused that same frame
slot for the XA_STATE field, so the read is of a slot written by other code.
An "uninitialised read" in this body needs a frame slot **nothing** writes on
the reaching path, and neither the plain, the `volatile` nor this `asm` form
gives one.

So the honest position for the case study is the one recorded elsewhere in
`analysis.md`: of the five injected variants, the four usable ones are
admitted, `frame-overrun` is refused on the stack budget, and the
uninitialised-read class has **no admitted-into-evidence formulation yet** —
`uninit-slot` folded, and this asm form is accepted for the reason above.

## What the run has to decide

Whether the verifier rejects it. The census says the class is expressible: 44
definitions are rejected with an `invalid read from stack` sentence (`stack`
class, e.g. `proc_task_name` `R1 off=0 size=1`), all 44 `rejected`
(`raw/verified-census-20261118T211847Z/entries.csv`). The pair file is
`raw/components/pair-case2-uninit-asm-filemap.json`; the run is
`scoped.py --run case2-v-uninit-asm-20261119 --rounds 1 --witness
--verified-only`, which also gives the case study the half it lacks.