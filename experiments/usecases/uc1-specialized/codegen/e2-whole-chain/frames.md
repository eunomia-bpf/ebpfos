# The compiled bodies keep frames Native drops, but that is not the 10%

## What the source IR says

The previous report attributed the compiled bodies' growth to frame traffic,
and `bodygrowth.md` named frame-pointer spills in `filemap_read`. Reading the
attributes in the source IR and the two disassemblies separates two things
that were run together.

The linked pre-optimization IR (`inputs/linked-ir.preopt.bc`) marks most
functions `optsize` and only some `"frame-pointer"="all"`. The kernel's own
rule in `kernel/Makefile` is `ifdef CONFIG_FRAME_POINTER ... else ifndef
CONFIG_FUNCTION_TRACER -> -fomit-frame-pointer`. This configuration sets
neither `CONFIG_FRAME_POINTER` nor `CONFIG_FUNCTION_TRACER`, and its own
objects carry `-fomit-frame-pointer` (checked in `build/mm/.shmem.o.cmd` and
`build/fs/.read_write.o.cmd`).

## What the two images do about it

| Read-chain function | Native frame pointer | Native frame | Compiled frame pointer | Compiled frame | Instructions |
|---|---|---:|---|---:|---:|
| `__x64_sys_pread64` | no | 0 | **yes** | 0 | 6 to 47 |
| `ksys_pread64` | no | 0 | **yes** | 48 | 42 to 46 |
| `rw_verify_area` | no | 0 | **yes** | 0 | 28 to 62 |
| `vfs_read` | no | 88 | **yes** | 128 | 116 to 181 |
| `filemap_read` | **yes** | 328 | yes | 400 | 214 to 317 |
| `shmem_file_read_iter` | yes | 32 | yes | 96 | 150 to 194 |
| `copy_page_to_iter` | yes | 0 | yes | 48 | 81 to 104 |

So the compiled bodies keep a frame pointer in the four functions where
Native drops it, and both bodies keep one in `filemap_read`.

## Why that is not the 10%

`filemap_read` carries 45 extra frame stores on its own, more than any single
chain member, and it has a frame pointer on both sides. Note that
`filemap_read` turns out not to be on the chain at all
([chain-members.md](chain-members.md)); the argument below does not depend on
that, because its point is that a function with a frame pointer on both sides
still gained 45 stores. `vfs_read` and
`__x64_sys_pread64` gain the frame pointer but record **zero** frame stores.
So the extra stores are not caused by the frame pointer; they are caused by
how the two bodies allocate registers.

The likely reason is in the attributes above: the source IR marks these
functions `optsize`, and the unit pipeline optimizes with `default<O2>` while
native was built with `-Os` from the same IR. `-Os` and `-O2` trade register
pressure against code size differently, and a body compiled for size keeps
more values in memory. That hypothesis is now tested and fails:
[os-probe.md](os-probe.md) re-ran a real unit's stage chain with
`default<Os>` and got byte-identical bitcode, because these functions already
carry `optsize` in their own attributes and that overrides the module default.
The bisect in [spills.md](spills.md) settles which: the IR never gains a stack
slot, so it is the BPF register allocator, which has eleven registers against
x86-64's sixteen.

## What this corrects

- `bodygrowth.md` said the read path's growth "is the stack" and named frame
  pointers as the cause. The stack traffic is real (101 extra stores across the derived chain) but the
  frame pointer is not what produces it; the functions that gain a frame
  pointer have no frame stores at all.
- The fork chain's growth *is* the address form (53 to 0 RIP-relative
  operands, 2 to 49 address-then-load), and that conclusion is unaffected.

## Consequence

The 5% the transform saves and the ~5% the image costs are separate, and the
image's cost has two contributors: the per-entry `pt_regs` windows (2.7 ns of
the read path's 18.8 ns gap) and ~16 ns of extra body work concentrated in
`filemap_read`. Neither is the frame pointer. Moving either is an emission
change; the second one most likely a change of optimization level for units.

## Evidence

`stackuse.json` and `bodies.json` here; the attribute groups in
`TREE/inputs/linked-ir.preopt.bc`; the native recipes in `TREE/build/*/.cmd`.
The commands are `stackuse.py` and `bodies.py` beside this file.
