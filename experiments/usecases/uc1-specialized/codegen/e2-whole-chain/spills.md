# The spills are register pressure, and IR cannot see them

## The bisect

`os-probe.md` left this open: which pipeline stage introduces the extra stack
stores. Running `filemap_read`'s IR through the retained stages of
`units/0_16681` and measuring it at each step:

| Stage | IR lines | `alloca` |
|---|---:|---:|
| `source` | 382 | 1 |
| `idioms` | 382 | 1 |
| `assembly` | 390 | 1 |
| `constant-data` | 390 | 1 |
| `kernel-globals` | 390 | 1 |
| `optimize` | 385 | 1 |
| `stack-records` | 385 | 1 |
| `memory-lowering` | 385 | 1 |
| `object-arguments` | 385 | 1 |
| `refine` | 385 | 1 |

The body moves by eight lines and back again, and keeps one `alloca`
throughout. There is no stage where the IR gains a stack slot. Yet the machine
code for the same function differs by 45 stores.

So the stores are not an IR transformation. They are the BPF backend's
register allocator spilling, and the IR cannot show them because the IR has no
spilled values to show.

## Why the allocator spills more

BPF version 4 has eleven general-purpose registers; x86-64 has sixteen. The
compiled body therefore starts with five fewer registers for the same live
set, and a body with `filemap_read`'s live ranges spills more.

The fork chain shows the same pattern independently, which is the check that
this is a general property rather than one function's accident: of fourteen
functions, ten move from zero stack stores in Native to one to five in the
compiled body, and the two largest  - `copy_process` (13 to 46) and
`cgroup_can_fork` (1 to 14)  - gain the most. A per-function effect tied to
register pressure predicts exactly that ordering.

## What this settles

The image's ~5% is now fully traced without an unexplained link:

1. Each replaced entry pays four `pt_regs` window checks, 2.7 ns of the read
   path's 18.8 ns gap (`cost-analysis.md`).
2. The bodies themselves pay register spills the x86 build avoids, because BPF
   has fewer registers; across the chain the compiler's own reachability record
   names, that is 101 extra stores over 38 bodies, led by `iov_iter_zero` (+16)
   and `vfs_read` (+14) ([chain-spills.md](chain-spills.md)).
3. Fork additionally pays address formation, 53 RIP-relative operands becoming
   0 and 2 address-then-load sites becoming 49 (`bodygrowth.md`).
4. Not the frame pointer (`frames.md`) and not the optimization level
   (`os-probe.md`).

## Consequence

None of the three costs is a mistake in the scheme: the windows make an entry
replaceable, and eleven-register spilling follows from targeting the kernel's
BPF machine. Moving the target below 1.0 means either not replacing every
entry, or making the bodies cheap enough that the spill cost falls inside the
5% the transform already saves.

## Limits

- The stage table is one function in one unit, chosen because its stage inputs
  are retained; it is not a corpus-wide bisect.
- The register-count argument is a capacity argument, not a measurement of
  spill decisions: naming an allocator heuristic would need the backend's own
  diagnostics for this function.

## Evidence

`TREE/units/0_16681/` stage bitcodes and `units/optimize.recipe.json`;
`stackuse.json` for both chains; `units/codegen.recipe.json` for the backend
flags (`-mtriple=bpf -mcpu=v4`).
