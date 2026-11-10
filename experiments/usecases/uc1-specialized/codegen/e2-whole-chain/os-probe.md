# The unit pipeline is already -Os; the spills come from somewhere else

## What was proposed and what it gave

`frames.md` ended with a hypothesis: the units are optimized with
`default<O2>` while Native was built `-Os`, so rebuilding at `Os` should
reduce the extra spills. That was cheap to test on one real unit rather than by
rebuilding 29,508 of them.

`units/0_16681` holds `filemap_read`. Its retained stage inputs allowed the
`optimize` stage to be re-run with `default<Os>` and then the rest of the chain
(`stack-records`, `memory-lowering`, `object-arguments`, `refine`) to be run on
that output.

**`default<Os>` and `default<O2>` produce byte-identical bitcode for this
unit.** The stage output with `Os` compares equal to the retained `optimize.bc`,
and the final `refine.bc` has the same 385 IR lines for `filemap_read`.

## Why

The functions already carry `optsize` in their own attribute set, taken from
the source IR:

```
attributes #0 = { noredzone nounwind null_pointer_is_valid optsize ... }
define hidden i64 @filemap_read(...) #0
```

An `optsize` function is optimized for size whatever the module-level default
is, so `default<Os>` and `default<O2>` cannot differ. The unit pipeline was
already compiling these bodies at size, which is what Native's `-Os` asked
for.

Removing `optsize` to let an `-O2` default take effect makes the body *longer*
in IR (385 to 478 lines for `filemap_read`), not shorter, so that is not the
lever either.

## So where are the 45 extra stores

Not in the optimization level, and not in the frame pointer (`frames.md`).
Counting from the machine code of the two images, `filemap_read` holds 13
stack stores in Native and 58 in the compiled body, with 28 and 35 stack loads
 - the same 13-to-58 that the IR-level count gave.

What remains is the unit pipeline's own IR transformations between `source.bc`
and `optimize.bc`, and the different register allocator the BPF backend uses.
The `assembly` stage alone adds eight IR lines to this function (382 to 390),
and the `optimize` stage then produces 385; the native build never sees those
stages. That bisect is in [spills.md](spills.md): no stage adds a stack slot, so the
stores are the BPF register allocator spilling, not an IR transformation.

## Consequence

The `Os` rebuild is not worth queueing: it changes nothing for these bodies.
The image's ~5% remains where `frames.md` put it, in the read chain's extra
stack traffic inside `filemap_read`, with the cause now known not to be the
optimization level and not the frame pointer.

## Evidence

`/tmp` scratch only, recomputable from `TREE/units/0_16681/{kernel-globals,
optimize,refine}.bc` and `TREE/units/optimize.recipe.json`; the two image
counts come from `stackuse.py`. No repository change was made.
