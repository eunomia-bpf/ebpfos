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
## The shape the census actually rejects: a byte-granular read past the
## initialised words of a slot

The 44 `invalid read from stack` rows split into two shapes, and the split
matters because only one of them can be written in C on purpose:

- **4 partial-initialisation rows** (`__arg_track_join`, `fill_from_stack`,
  `arg_merge_offsets`, and one more), all `off -30+0 size 2`;
- **34 whole-slot rows**, all `R<n> off=0`, and the ones I traced are **stack
  arguments**: a callee reads its own first argument slot before the caller
  wrote it.

`proc_task_name` (`object-0_1540.o`, batch 000) is the one to copy, and the
verifier's own trace says exactly why it fails. `strscpy_pad`'s loop at
instructions 64-69 walks `r3` up from 0; at `r3 = 144` it computes
`r1 = r10 - 144 + 144 = r10` and reads `*(u8 *)(r1 + 0)` — one byte past the
end of a 144-byte array, i.e. `fp-144` itself. The initialisation at
instructions 3-10 writes whole 8-byte slots (`r10-88` down to `-120`), so a
read at a **byte** offset inside a slot nothing wrote is what the verifier
refuses: `fp-144=mmmmmmmm` in its state dump is the tell.

So the form to aim for is not "a local no one writes" (impossible here:
`-ftrivial-auto-var-init=zero` writes every local slot) but "a byte-granular
read of a slot whose words were never initialised" — a variable-length copy
that can run one past the array it fills. That is expressible in source, and it
is the shape the case study's uninitialised-read half needs.

## Measured: the byte-granular form IS refused, in the census's own sentence

Built from the trace above and run (`raw/components/case2-uninit-byte-filemap`,
pair file `raw/components/pair-case2-uninit-byte-filemap.json`). The source is
committed as
`experiments/usecases/agent-self-change/variants/filemap_get_entry-uninit-byte.c`
(the directory the other six variants live in), so the body is rebuildable:

```
python3 experiments/usecases/component-composition/versions.py \
  --tree /workspaces/store/trees/edit-loop-native \
  --holder function:filemap_get_entry --release baseline \
  --out <dir> \
  --agent-source experiments/usecases/agent-self-change/variants/filemap_get_entry-uninit-byte.c
```

Run on the committed file it produces the same 81-instruction candidate whose
disassembly is identical to the measured body except for the external call's
symbol index (`call 0x8ff0` against `0xd118`, an address, not a code
difference), so the refusal below is reproducible from git and not only from a
`raw/` directory.

The injected lines:

```c
volatile unsigned char frame[16];
int length = (int)((unsigned long)folio & 0x1f);   /* runtime bound */
frame[0] = (unsigned char)index;
for (int i = 1; i <= length; i++)
	before += frame[i];
```

Why it has to be a runtime bound and why a plain local could not work:
`-ftrivial-auto-var-init=zero` writes whole words **and sub-word prefixes**
(measured in the produced body: stores to `r10-0x40`, then `*(u8 *)(r10-0x42)`,
`*(u16 *)(r10-0x44)`, `*(u32 *)(r10-0x48)`), so **no byte inside a declared
local is ever uninitialised in this configuration**. A compile-time index lets
the compiler place the array where a neighbouring store covers the read
(measured twice: the read landed on `r10-0x20` and `r10-0x40`, both written).
A runtime bound derived from `folio` keeps the loop unbounded to the compiler,
so the read can walk past the array — exactly what `strscpy_pad` does.

Two measurements, same body (81 instructions; baseline 63):

| reading | result |
|---|---|
| `--verify-only` load (`raw/probe-uninit-byte-20261119`) | `status rejected`, `first_error_class stack`, sentence **`invalid read from stack R3 off=0 size=1`** at `before += frame[i]; @ filemap.c:1904` |
| `scoped.py --verified-only` rehearsal (`case2-v-uninit-byte-20261119`) | left (agent) `loader_rc 1`, `linked 0`, `refused 1`, `refusal_error -13`; right (image) `loader_rc 0`, `linked 1`, `restored 1` |

The refusal sentence is the same one 44 census definitions get
(`proc_task_name` `R1 off=0 size=1`), so the class is now admitted-into-evidence
in the form the case study needs: an uninitialised frame read, refused by the
verifier, with the ordinary body beside it still linking.
