# Source units carry the debug types their code uses (2026-11-08)

Maintainer, 2026-11-07 23:55Z: "13038 个单元变化这个要先修, 不要等 B."

## What changed 13,038 units

Job 523's extraction found 13,038 of 21,212 units changed after NOHASH's
kernel commit e07129776, which recompiled 508 objects. That commit changed
include/linux/bpf.h: `struct bpf_prog_aux` and `struct bpf_kop` lost fields,
and the declarations after line 1099 moved up 15 lines.

Each unit carried the transitive closure of its debug types, with their
declaration lines. `struct bpf_prog_aux` is reachable through pointers from
sock, cgroup, net_device and other core records, so the edit reached units
whose code works on other records. In a sample of 120 changed and 120 unchanged
units, 105 changed units reach bpf.h types and 2 unchanged ones do; changed
units hold 2,259 composite types on average, unchanged ones 249.

## Change

`tools/componentizer/whole_kernel/unit_debug_types.h`, called when a unit is
written: full definitions remain for the types of the unit's functions,
variables, globals and facts, for the records its instructions name (GEP,
alloca, global and byval types), for what those hold by value, and for records
reached from them through at most two pointers (`--debug-type-depth`, default
2). A record reached only farther away becomes a declaration marked
artificial. Types drop their declaration lines, and files drop checksums.

Type descriptions match records against the native BTF graph and require a
unique full match. `ImageTypes::describes` (btf_image_types.h) now treats an
artificial declaration as it already treated a generated parameter's nested
declaration: the native graph supplies the layout, and the outer record's
match stays unique.

## Results

Simulated edit on the tree's linked IR (experiments/edit-loop/unit_churn.py):
182,190 debug fields declared in bpf.h after line 1099 move up 15 lines, and
the 224 `bpf_prog_aux` definitions lose their last member. Units whose bytes
change, of 21,209:

| units tool | changed units |
|---|---|
| before (full closure) | 11,532 |
| pointer depth 2 | 1,500 |
| pointer depth 3 | 4,667 |

Of the 1,500 at depth 2, 1,470 keep `bpf_prog_aux`'s definition within two
pointers (its layout changed), and 30 hold code or declarations from bpf.h.
One full extraction takes 2.6 GB instead of 7.0 GB.

Lowering, 300 sampled units, every stage, before against after
(experiments/edit-loop/unit_types_check.py):

| after | stage | BPF code and relocations | IR and descriptions |
|---|---|---|---|
| depth 2, plain declarations | 300 same | 300 same | 299 same; 18261 loses 2 pointee descriptions |
| depth 3, plain declarations | 300 same | 300 same | 299 same; 18261 the same |
| depth 2, artificial declarations | 300 same | 300 same | 298 same; 12502 (30 to 32) and 7418 (2 to 5) gain descriptions, every other unit keeps its own |

All 300 compile in every arm. The two gains are graphs whose full source
closure differed from native BTF beyond the cut; the native graph now
describes them.

tools/componentizer/whole_kernel/test_lazy_units.py failed before this change
and passes with it: the unchanged `caller` unit held the MD5 checksum of
verifier.c, which changes with verifier.c. Kernel units already come without
checksums.

The small table is unit-types-20261108.csv beside this file.

## Follow-up, 2026-11-08 05:30

- The first version left a second copy of a function's local record in its
  unit: the record's scope, the original subprogram, still retained the old
  copy (tools/aot/test_compile_class.py caught it). Scopes reached through a
  type now name roots too and are remapped; 28 kernel units change.
- Lowering ran one process per pass, 28 per unit, about 0.1 to 0.13 s of
  process cost each against about 0.9 s of pass work per unit in all. Each
  pass group (10 groups, plus type names and codegen) is now one make edge and
  one opt process, and a stage process imports only runtime/link/pipeline.py:
  the environment comes from the stage's recipe.
- Check of all three against job 526's code and units, 300 sampled units:
  stage, IR with type descriptions, and BPF code the same in 300.
