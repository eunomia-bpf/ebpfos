# The scope replaces one entry, not many

## A correction to what this workstream assumed

The notes to a successor said a lower ratio would need "fewer replaced
entries". That assumed the package replaces a set of functions. It does not:

- `specialized/package/image.tsv` has one row: `__x64_sys_pread64`.
- `entries.json` holds one entry, whose `scope_records` has one root.
- Its source origins list **198 inlined functions**, including `vfs_read`,
  `shmem_file_read_iter` and `rw_verify_area`.

So the whole private chain lives inside a single replaced entry, and the
per-entry cost is paid once per syscall, not once per chain function. Fewer
entries is not available as a lever here; there is only one.

## What the entry actually costs

The compiled body is 47 instructions against Native's 6, and carries four
`movabs` sites  - one per `pt_regs` argument offset, the four windows
`cost-analysis.md` measured at 2.7 ns per call. That is the entire entry-side
cost of this package, and it is already as small as "one replaced entry" can
be.

The rest of the gap is inside the body: the inlined chain's register spills
(`spills.md`) and, for fork, address formation.

## What this changes

Nothing in the measured numbers, and one thing in the conclusion: the
remaining levers are not about which entries to replace but about the bodies.
Either the spilled cost of a 198-function inlined chain comes down, or the
five percent the transform saves has to outweigh it. Both are compilation
changes.

## Evidence

`TREE/inputs/usecases/specialization/specialized/package/{image.tsv,
entries.json}`; the two bodies' instruction counts from `TREE/inputs/
{native,aot}.vmlinux`.
