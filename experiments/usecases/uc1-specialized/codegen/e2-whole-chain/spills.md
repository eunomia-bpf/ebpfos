# Frame traffic appears after IR lowering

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

The extra stores appear after these IR stages. Backend register allocation
and the JIT's native-frame/call preservation both introduce machine-level
traffic; an unchanged IR `alloca` count does not separate those contributions.
The allocator's own MIR is needed to identify its individual spill decisions.

## Why the allocator spills more

Standard BPF exposes R0–R9 and a read-only frame pointer. The allocatable x86-64 set
also depends on frame, call and scratch-register contracts; subtracting the
two architectural register counts does not predict a body's spill count.
The observed frame growth is consistent with register pressure. Later
source-ABI sixth-argument allocation and its execution controls are recorded
in [analysis.md](analysis.md#existing-sixth-register-allocation-2026-11-14).

The fork chain shows the same pattern independently, which is the check that
this is a general property rather than one function's accident: of fourteen
functions, ten move from zero stack stores in Native to one to five in the
compiled body, and the two largest  - `copy_process` (13 to 46) and
`cgroup_can_fork` (1 to 14)  - gain the most. A per-function effect tied to
register pressure predicts exactly that ordering.

## What this settles

The historical observations identify several emission-cost classes; they do
not fully decompose the measured elapsed gap:

1. The historical entry has four stock-JIT probe-load range tests. They are
   not required for entry replacement. The old `getpid` comparison measured
   a total 2.7 ns entry delta, without isolating those tests (`cost-analysis.md`).
2. The bodies themselves pay register spills the x86 build avoids, because BPF
   has fewer registers; across the chain the compiler's own reachability record
   names, that is 101 extra stores over 38 bodies, led by `iov_iter_zero` (+16)
   and `vfs_read` (+14) ([chain-spills.md](chain-spills.md)).
3. Fork additionally pays address formation, 53 RIP-relative operands becoming
   0 and 2 address-then-load sites becoming 49 (`bodygrowth.md`).
4. Not the frame pointer (`frames.md`) and not the optimization level
   (`os-probe.md`).

## Consequence

The stock probe tests and emitted address forms are optimization targets,
not architectural requirements of replacement. Register traffic must be
reduced while preserving the actual ABI and live values. In the current JIT,
R9 carries the sixth native argument, R10/R11 serve scratch operations, and
R12 also serves aligned native frames and arena addressing; those registers
cannot simply be reassigned as an unqualified spill cache.

Crossing Native still requires a matched generic denominator and a measured
specialization gain larger than its overhead. The historical approximately
5% generic-to-specialized gain and the static frame counts establish no
current Native speedup; [headroom-analysis.md](../../headroom-analysis.md)
states the cohort-specific threshold.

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

## Stack counter qualification, November 17

The historical frame-store/load counters count explicit MOV accesses through
frame/stack bases; Native PUSH/POP and the compiled LEAVE frame-pointer pop
were outside those counters. They cannot be read as total stack memory
traffic or allocator-only spill counts. The same diagnostic now retains
those separate instruction forms. On the current fourteen-body fork subset,
tracked stores are 81 Native / 124 compiled and tracked loads 133 / 220,
whereas explicit MOV stores alone are 22 / 109 and loads 74 / 205.
This newer static subset does not recompute the older read-chain observation
or explain a measured fraction of its latency. Per-definition data and limits
are in [the performance analysis](../../../../perf/attribution/analysis.md).
