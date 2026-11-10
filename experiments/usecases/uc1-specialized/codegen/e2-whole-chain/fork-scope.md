# A fork scope is generatable; measuring it is a package, not a script

The read chain has a package whose `source_origins.inlined` is the authority
for membership. The fork figures have a hand-written list of fourteen names,
which `fork-list.md` shows is accurate but covers only a sample of a
~60-callee path. This records whether the same authority can be produced for
fork.

## It can

- `copy_process` is in the tree's callable-symbol table (`inputs/
  native-callable-symbols.txt`), so the compiler can accept it as a chain
  member rather than only as a root.
- The kernel has `__x64_sys_fork`, `__x64_sys_vfork` and `__x64_sys_clone`
  as entry roots in the image, and `kernel_clone` between them and
  `copy_process`.

So the existing generator, whose options are
`--inline-chain=ROOT --extract-chain --constant-field=...`, can be pointed at
`__x64_sys_fork` with the same file-operations assumption removed, and its
dependency walker would produce a fork chain with the same kind of recorded
reachability.

## What it costs

The specialized package's intermediate `specialized.ll` is 754 MB and its
`special-prepare` takes twenty to twenty-five minutes when the packages are
stale. A second package of comparable shape is the same order. That is a queue
job, not a step inside an analysis turn, and it was not run here.

## Why it is worth doing, and when

The fork attribution currently rests on fourteen functions chosen by hand. The
read chain's error showed what hand lists cost: three successive figures, 76,
then 26, then 101. A generated fork package would remove that class of
question from the fork side and give the ratio for that path a denominator
that came from the compiler.

It does not change any number in this brief, all of which are about the pread
path; it strengthens the fork explanation that sits beside them.

## What a successor would run

1. A `config.json` with `root: __x64_sys_fork` and no field substitution,
   beside the pread one, so the same `source.py` phases apply.
2. `special-prepare` for that scope, as a queue job at the current revision.
3. `stackuse.py --entries <that package>/entries.json` for the derived chain,
   and `bodies.py`/`dataloads.py` the same way.

The scripts already accept any `--entries`, so nothing else needs writing.

## Evidence

`TREE/inputs/native-callable-symbols.txt` (copy_process callable),
`TREE/units/codegen.recipe.json` and `TREE/inputs/usecases/specialization/
specialized.ll` (the 754 MB intermediate and the package phase's size).
